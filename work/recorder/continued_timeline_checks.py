"""Synthetic journals only. No media, device access, or live capture."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import continued_timeline as ct
else:
    import continued_timeline as ct


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.dest = self.root / "combined"
        self.a = self.part("A", 1000, 600, [
            (500, "start"), (1000, "clean_tutorial"), (1100, "phase", {"phase": "01"}),
            (1500, "play"), (4000, "result", {"loop": 728}),
            (4100, "phase", {"phase": "26", "loop": 729}),
            (9500, "interrupted"), (9600, "error", {"detail": "editor mismatch"}),
            (11000, "game_closed")])
        self.c = self.part("C", 19018, 420, [
            (-800, "launched"), (600, "resume"), (1000, "phase", {"phase": "26"}),
            (2000, "play"), (5000, "pending_end"), (5500, "stats"),
            (5000, "finish", {"verified_ns": 24_518_000_000}), (7100, "game_closed")])

    def part(self, name, zero_ms, frames, events):
        d = self.root / name
        d.mkdir()
        meta = dict(video_zero_qpc_ns=zero_ms * 1_000_000, video_frames=frames,
                    video_fps=60, video_width=2560, video_height=1440, sample_rate=48000)
        (d / "sync.json").write_text(json.dumps(meta), encoding="utf-8")
        with (d / "tas.jsonl").open("w", encoding="utf-8") as f:
            for ms, kind, *extra in events:
                e = dict(event=kind, qpc_ns=(zero_ms + ms) * 1_000_000)
                if extra:
                    e.update(extra[0])
                f.write(json.dumps(e) + "\n")
        return d

    def test_full_elapsed_time_and_existing_splits(self):
        src = (self.a / "tas.jsonl").read_bytes()
        info = ct.build_timeline([self.a, self.c], self.dest)
        self.assertEqual((self.a / "tas.jsonl").read_bytes(), src)
        self.assertEqual(info["gaps"], [481])
        self.assertEqual(info["frames"], [600, 420])
        self.assertEqual(info["game_seconds"], 1501/60)
        self.assertEqual(info["timer_seconds"], 22.518)
        self.assertFalse(info["continuous"])
        self.assertEqual(info, json.loads((self.dest / "continuation.json").read_text()))
        zero, count, events = ct.sidebar.read(self.dest)
        self.assertEqual((zero, count), (1_000_000_000, 1501))
        journal = list(events)
        stamps = [e["qpc_ns"] for e in journal]
        self.assertEqual(stamps, sorted(stamps))
        self.assertEqual([e["qpc_ns"] for e in journal if e["event"].startswith("gap_")],
                         [11_000_000_000, 19_018_000_000])
        self.assertIn("editor mismatch", [e.get("detail") for e in journal if e["event"] == "part_error"])
        ls = ct.ls_splits.build(self.dest)
        self.assertEqual(ls["names"], ["Tutorial", "Rat Hunt", "Final Input", "Ending 3"])
        self.assertEqual(ls["times"], [2_000_000_000, 5_000_000_000, 21_018_000_000, 24_018_000_000])
        self.assertEqual(ls["mode"], "finish")
        with self.assertRaises(FileExistsError):
            ct.build_timeline([self.a, self.c], self.dest)

    def test_two_gaps_round_cumulative_offsets_only_once(self):
        b = self.part("B", 14009, 120, [
            (100, "resume"), (500, "phase", {"phase": "26"}),
            (1400, "interrupted"), (1401, "error")])
        info = ct.build_timeline([self.a, b, self.c], self.dest)
        self.assertEqual(info["gaps"], [181, 180])
        self.assertEqual(info["offsets"], [0, 781, 1081])
        self.assertEqual(info["total_frames"], 1501)
        self.assertEqual(info["timer_seconds"], 22.518)
        self.assertEqual(info["recorded_seconds"], 19)
        for gap in info["gap_details"]:
            self.assertEqual(gap["silence_samples"], 800 * gap["frames"])
            self.assertLessEqual(abs(gap["end_ns"] - gap["visible_end_ns"]), 8_333_334)
        self.assertEqual(len(ct.ls_splits.build(self.dest)["times"]), 4)

    def test_lost_or_ambiguous_attempt_is_rejected(self):
        fail = self.part("lost", 15000, 60, [(100, "resume"), (900, "interrupted")])
        fresh = self.part("new", 15000, 60, [(100, "start"), (200, "play")])
        overlap = self.part("overlap", 9500, 180, [(500, "error")])
        for parts in ([self.a, fail], [self.a, fresh, self.c],
                      [self.a, overlap, self.c], [self.a, self.a], [self.c, self.a]):
            with self.subTest(parts=parts):
                with self.assertRaises(ValueError):
                    ct.build_timeline(parts, self.dest)
                self.assertFalse((self.dest / "tas.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
