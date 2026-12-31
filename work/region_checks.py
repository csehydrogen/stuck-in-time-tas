"""Compare sparse and full recognition offline, using generated frames and optional archived PNGs.

Run from work with python -B -m unittest -v region_checks.
No TAS runner, desktop APIs, input, or saves are needed.
"""
import ctypes as c
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import tas_ui
import tas_regions
from tas_regions import REGIONS
from v0late_marker import detect


ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "recorder/runs/sit_defer_20261230_181110"
RESET = DEMO.with_name(DEMO.name + "_reset")
FINAL = ROOT.parent / "outputs/Ending3-v0-live/f/733"
SAMPLES = {
    DEMO: ("menu", "first-input", "test-end"),
    RESET: ("menu", "new-game"),
    FINAL: ("menu", "ready", "entered", "at1530s", "unclassified", "story",
            "at1560s", "latest", "marker", "end"),
}


def archived(folder, name):
    with Image.open(folder / (name + ".png")) as image:
        return tas_ui.normalize(image)


def sparse(frame, kind):
    canvas = np.zeros((720, 1280, 3), dtype=np.int16)
    for x0, y0, x1, y1 in REGIONS[kind]:
        canvas[y0:y1, x0:x1] = frame[y0:y1, x0:x1]
    return canvas


def title(frame):
    return tas_ui.match(frame), tas_ui.title_type(frame)


def pattern(x, y, width, height):
    """RGB pixels in desktop coordinates, with distinct even/odd samples."""
    xx = np.arange(x, x + width, dtype=np.int32)[None, :]
    yy = np.arange(y, y + height, dtype=np.int32)[:, None]
    rgb = np.empty((height, width, 3), dtype=np.uint8)
    rgb[..., 0] = (xx * 13 + yy * 7) % 251
    rgb[..., 1] = (xx * 5 - yy * 23) % 239
    rgb[..., 2] = (xx * 31 + yy * 11) % 233
    return rgb


class FakeDesktop:
    """Mock user32 and gdi32. The DIB pointer owns only a NumPy test array."""
    def __init__(self, fail=None):
        self.fail = fail
        self.calls = []
        self.copies = []

    def result(self, method, value):
        self.calls.append(method)
        return 0 if method == self.fail else value

    def GetDC(self, hwnd):
        return self.result("get", 1)

    def CreateCompatibleDC(self, src):
        return self.result("create", 2)

    def CreateDIBSection(self, src, info, usage, pointer, section, offset):
        header = c.cast(info, c.POINTER(c.c_int32))
        width, height = header[1], -header[2]
        self.bitmap = np.full((height, width, 4), 0xED, dtype=np.uint8)
        c.cast(pointer, c.POINTER(c.c_void_p))[0] = self.bitmap.ctypes.data
        return self.result("bitmap", 3)

    def SelectObject(self, dst, obj):
        if (dst, obj) == (2, 3):
            return self.result("select", 4)
        if (dst, obj) != (2, 4):
            raise AssertionError("Expected the previous bitmap to be restored")
        return self.result("restore", 3)

    def BitBlt(self, dst, dx, dy, width, height, src, x, y, rop):
        self.copies.append((dst, dx, dy, width, height, src, x, y, rop))
        if not self.result("copy", 1):
            return 0
        self.bitmap[dy:dy+height, dx:dx+width, :3] = pattern(x, y, width, height)[:, :, ::-1]
        return 1

    def GdiFlush(self):
        return self.result("flush", 1)

    def DeleteObject(self, bitmap):
        return self.result(("delete_bitmap", bitmap), 1)

    def DeleteDC(self, dst):
        return self.result(("delete_dc", dst), 1)

    def ReleaseDC(self, hwnd, src):
        return self.result(("release", hwnd, src), 1)


class RegionCopyTests(unittest.TestCase):
    cleanup = ["restore", ("delete_bitmap", 3), ("delete_dc", 2), ("release", None, 1)]

    def test_qhd_exact_source_and_sparse_rgb(self):
        for x0, y0 in ((2560, 0), (-2560, -476)):
            full = tas_ui.normalize(Image.fromarray(pattern(x0, y0, 2560, 1440)))
            for kind in ("state", "title", "ending"):
                with self.subTest(kind=kind, origin=(x0, y0)):
                    mock = FakeDesktop()
                    with patch.object(tas_regions, "api", return_value=(mock, mock)):
                        frame, pixels = tas_regions.grab_regions((x0, y0, 2560, 1440), kind)
                    copies = []
                    row = count = 0
                    for x, y, right, bottom in REGIONS[kind]:
                        w, h = 2 * (right - x), 2 * (bottom - y)
                        copies.append((2, 0, row, w, h, 1, x0 + 2*x, y0 + 2*y, 0x00CC0020))
                        row += h
                        count += w * h
                    self.assertEqual(mock.copies, copies)
                    self.assertEqual(pixels, count)
                    self.assertLess(pixels, 2560 * 1440)
                    self.assertEqual(frame.dtype, np.int16)
                    self.assertTrue(np.array_equal(frame, sparse(full, kind)))
                    self.assertEqual(mock.calls[-5:], ["flush"] + self.cleanup)

    def test_resources_released_at_each_failure(self):
        for fail, cleanup in (("get", []), ("create", self.cleanup[3:]),
                              ("bitmap", self.cleanup[2:]), ("select", self.cleanup[1:]),
                              ("copy", self.cleanup), ("flush", self.cleanup)):
            with self.subTest(fail=fail):
                mock = FakeDesktop(fail)
                with patch.object(tas_regions, "api", return_value=(mock, mock)):
                    with self.assertRaises(OSError):
                        tas_regions.grab_regions((2560, 0, 2560, 1440), "state")
                self.assertEqual(mock.calls[mock.calls.index(fail) + 1:], cleanup)


class RegionTests(unittest.TestCase):
    def test_region_bounds(self):
        for kind in ("state", "title", "ending"):
            with self.subTest(kind=kind):
                self.assertTrue(REGIONS[kind])
                for x0, y0, x1, y1 in REGIONS[kind]:
                    self.assertTrue(0 <= x0 < x1 <= 1280)
                    self.assertTrue(0 <= y0 < y1 <= 720)

    def test_archived_full_vs_sparse(self):
        if any(not (d/(name+'.png')).is_file() for d,names in SAMPLES.items() for name in names):
            self.skipTest('Optional local screenshot archive')
        states, titles, endings = set(), set(), set()
        for folder, names in SAMPLES.items():
            for name in names:
                with self.subTest(folder=folder.name, name=name):
                    frame = archived(folder, name)
                    full_state, full_title, full_end = tas_ui.state(frame), title(frame), detect(frame)
                    states.add(full_state)
                    titles.add(full_title[1])
                    endings.add(None if full_end is None else full_end["settled"])
                    self.assertEqual(tas_ui.state(sparse(frame, "state")), full_state)
                    self.assertEqual(title(sparse(frame, "title")), full_title)
                    self.assertEqual(detect(sparse(frame, "ending")), full_end)
        # Require both negative and positive controls so a broken recognizer
        # cannot pass simply by returning 'unknown' or None for all samples.
        self.assertTrue({"ready", "busy", "unknown"} <= states)
        self.assertTrue({"new", "existing", "unknown"} <= titles)
        self.assertEqual(endings, {None, False, True})

    def test_toggle_and_menu_flags(self):
        for kind, region, color in (
            ("toggle", np.s_[685:695, 859:881], (155, 95, 30)),
            ("menu", np.s_[37:264, 1010:1115], (50, 120, 50)),
        ):
            with self.subTest(kind=kind):
                frame = np.full((720,1280,3),90,dtype=np.int16)
                for top in (4,26):
                    frame[top:top+22,945:968]=25
                    frame[top:top+22,968:998]=55
                self.assertEqual(tas_ui.state(frame),"ready")
                frame[region] = color
                self.assertEqual(tas_ui.state(frame), kind)
                self.assertEqual(tas_ui.state(sparse(frame, "state")), kind)

    def test_story_and_tutorial_templates(self):
        # Populate the feature window from the existing calibration arrays.
        # This covers story, tutorial and panel transitions missing from PNGs.
        for label, template in tas_ui.refs().items():
            with self.subTest(label=label):
                image = Image.fromarray(template.astype(np.uint8))
                feature = image.resize((745, 498), Image.Resampling.NEAREST)
                frame = np.zeros((720, 1280, 3), dtype=np.int16)
                frame[135:633, 345:1090] = np.asarray(feature)[:, :, None]
                self.assertEqual(tas_ui.match(frame), label)
                self.assertEqual(title(sparse(frame, "title")), title(frame))


if __name__ == "__main__":
    unittest.main()
