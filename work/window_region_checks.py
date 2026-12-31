"""Offline checks for window-relative BGRA strips. No Win32 or FFmpeg calls.

Run with python -B -m unittest -v window_region_checks.
"""
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

import tas_regions
import tas_ui


HWND = 0x13579
WORK = Path(__file__).resolve().parent
RUNS = WORK / "recorder" / "runs"


def pattern(width, height):
    # Same RGB pattern as region_checks.pattern(0, 0, width, height).
    # Avoid importing its ending detector, which reads installed game assets.
    x = np.arange(width, dtype=np.int32)[None, :]
    y = np.arange(height, dtype=np.int32)[:, None]
    rgb = np.empty((height, width, 3), dtype=np.uint8)
    rgb[..., 0] = (x*13+y*7) % 251
    rgb[..., 1] = (x*5-y*23) % 239
    rgb[..., 2] = (x*31+y*11) % 233
    return rgb


def expected_strips(width, height, kind):
    """Independent client-relative rectangles, with native pixels and row offsets."""
    packed = []
    row = 0
    for l, t, r, b in tas_regions.REGIONS[kind]:
        x, y = l*width//1280, t*height//720
        w, h = -(-r*width//1280)-x, -(-b*height//720)-y
        packed.append((x, y, w, h, row))
        row += h
    return packed


def pack_bgra(rgb, rects):
    # Nonzero padding and unrelated alpha make leaks, flips and channel swaps visible.
    pitch = max(w for _, _, w, _, _ in rects)
    rows = sum(h for _, _, _, h, _ in rects)
    out = np.full((rows, pitch, 4), 253, dtype=np.uint8)
    for i, (x, y, w, h, row) in enumerate(rects):
        out[row:row+h, :w, :3] = rgb[y:y+h, x:x+w, ::-1]
        out[row:row+h, :w, 3] = 64 + i
    return out.tobytes()


class WindowRegionTests(unittest.TestCase):
    def check_window(self, rgb, origin, kind):
        height, width = rgb.shape[:2]
        rects = expected_strips(width, height, kind)
        raw = pack_bgra(rgb, rects)
        with patch.object(tas_regions, "_window_pixels", return_value=raw) as pixels:
            sparse, count = tas_regions.grab_window_regions(HWND, (*origin, width, height), kind)
        pixels.assert_called_once()
        handle, w, h, strips, pitch, rows = pixels.call_args.args
        self.assertEqual((handle, w, h), (HWND, width, height))
        self.assertEqual([tuple(s[:5]) for s in strips], rects)
        self.assertEqual(pitch, max(r[2] for r in rects))
        self.assertEqual(rows, sum(r[3] for r in rects))
        self.assertEqual(count, sum(w*h for _, _, w, h, _ in rects))
        self.assertEqual(sparse.dtype, np.int16)
        full = tas_ui.normalize(Image.fromarray(rgb))
        reference = np.zeros((720, 1280, 3), dtype=np.int16)
        for x0, y0, x1, y1 in tas_regions.REGIONS[kind]:
            reference[y0:y1, x0:x1] = full[y0:y1, x0:x1]
        self.assertTrue(np.array_equal(sparse, reference))
        return sparse

    def test_coordinates_colors_and_sampling(self):
        for w, h, origin in ((2560, 1440, (2560, 0)), (2560, 1440, (-2560, -476)),
                             (1920, 1080, (320, 180)), (1280, 720, (0, 0))):
            rgb = pattern(w, h)
            for kind in ("state", "title", "ending"):
                with self.subTest(size=(w, h), origin=origin, kind=kind):
                    self.check_window(rgb, origin, kind)

    def test_archived_states_are_preserved(self):
        for path, expected in (
            (RUNS / "sit_run_20261230_203232/failure.png", "unknown"),
            (RUNS / "sit_run_20261230_190758/failure.png", "ready"),
            (WORK.parent / "outputs/Ending3-v0-live/f/733/at1530s.png", "busy"),
        ):
            with self.subTest(path=path):
                if not path.exists():
                    self.skipTest("Optional local screenshot")
                with Image.open(path) as image:
                    native = np.asarray(image.convert("RGB").resize((2560, 1440), Image.Resampling.NEAREST))
                self.assertEqual(tas_ui.state(tas_ui.normalize(Image.fromarray(native))), expected)
                frame = self.check_window(native, (2560, 0), "state")
                self.assertEqual(tas_ui.state(frame), expected)

    def test_invalid_window_output_does_not_become_an_observation(self):
        rects = expected_strips(2560, 1440, "state")
        size = max(r[2] for r in rects) * sum(r[3] for r in rects) * 4
        for n in (0, size-1, size+1):
            with self.subTest(byte_count=n):
                with patch.object(tas_regions, "_window_pixels", return_value=bytes(n)):
                    with self.assertRaisesRegex(OSError, "Incomplete"):
                        tas_regions.grab_window_regions(HWND, (2560, 0, 2560, 1440), "state")

    def test_whole_client_cannot_be_requested(self):
        with patch.object(tas_regions, "_window_pixels") as pixels:
            with self.assertRaisesRegex(ValueError, "region limited"):
                tas_regions.grab_window_regions(HWND, (2560, 0, 2560, 1440), "client")
            pixels.assert_not_called()

    def test_capture_failure_is_not_replaced_with_stale_pixels(self):
        with patch.object(tas_regions, "_window_pixels", side_effect=OSError("timeout")) as pixels:
            with self.assertRaisesRegex(OSError, "timeout"):
                tas_regions.grab_window_regions(HWND, (2560, 0, 2560, 1440), "state")
            pixels.assert_called_once()

    def test_hotplug_during_read_discards_old_desktop_and_rechecks_window(self):
        import tas_io
        g=object.__new__(tas_io.Game)
        g.events=Mock()
        g.h=HWND
        old=(2560,0,2560,1440)
        moved=(1080,476,2560,1440)
        boxes=iter([old,moved,moved,moved])
        def geometry():
            current=next(boxes)
            g.window_capture=current==moved
            return current
        g.box=geometry
        with patch.object(tas_io,'grab_regions',return_value=('old',126424)) as first, \
             patch.object(tas_io,'grab_window_regions',return_value=('new',126424)) as retry:
            self.assertEqual(g.frame('state'),'new')
        first.assert_called_once_with(old,'state')
        retry.assert_called_once_with(HWND,moved,'state')
        self.assertEqual(g.events.call_count,1)
        self.assertEqual(g.events.call_args.kwargs['source'],'window')

    def test_lost_focus_in_window_read_is_fatal(self):
        import tas_io
        g=object.__new__(tas_io.Game)
        g.events=Mock()
        g.h=HWND
        g.window_capture=True
        g.box=Mock(side_effect=[(1080,476,2560,1440),tas_io.Stop('Game lost focus')])
        with patch.object(tas_io,'grab_window_regions',return_value=('unsafe',126424)):
            with self.assertRaisesRegex(tas_io.Stop,'lost focus'):g.frame('state')
        g.events.assert_not_called()


if __name__ == "__main__":
    unittest.main()
