"""Offline timing and transition checks for Runner.run_loop.

Run with python -B -m unittest -v deferred_read_checks.
No Runner constructor, live desktop, planner, saves, or media are used.
"""
import sys
import unittest
import tas_regions  # Keep NumPy loaded across the temporary module mocks.
from types import SimpleNamespace
from unittest.mock import Mock, patch

# Do not load the simulator or its game-data readers. The actual wait loop
# and the actual Runner methods operate on synthetic state and a fake clock.
with patch.dict(sys.modules, {
    "tas_run": SimpleNamespace(signature=lambda a: a["loop"], emit_phase=None),
    "v0late_marker": SimpleNamespace(detect=None),
    "tas_ui": SimpleNamespace(normalize=None, match=None, state=None, third_ending=None),
}):
    import tas_io
    import tas_play


class Clock:
    t = 0.0

    def perf_counter(self):
        return self.t

    monotonic = perf_counter

    def perf_counter_ns(self):
        return int(self.t * 1e9)

    def sleep(self, duration):
        self.t += duration


class DeferredReadTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.reads = []
        self.screen = lambda t: "busy" if t < 45 else "ready"
        self.plan = dict(phase="01", action="Training", keys="WE", seconds=45, final=False)
        g = self.g = object.__new__(tas_play.Runner)
        g.record = False
        g.defer_reads = True
        g.frame_calls = 0
        g.period = g.min_period = .023
        g.pending = None
        g.events = Mock()
        g.events.folder = None
        g.idle = Mock()
        g.check = lambda: None
        g.tap = Mock(side_effect=lambda key, duration: self.clock.sleep(duration))
        # Keep Runner.frame's real accounting but intercept its superclass
        # before any screen access. No keyboard backend is initialized.
        self.enterContext(patch.object(tas_io.Game, "frame", self.frame))
        g.forecast_plan = Mock(return_value=None)
        g.enter = Mock(side_effect=AssertionError("Unexpected preview"))
        g.edit = lambda a, keys: a
        g.snapshot = Mock(side_effect=AssertionError("Unexpected snapshot"))
        self.enterContext(patch.object(tas_io, "time", self.clock))
        self.enterContext(patch.multiple(
            tas_play, time=self.clock, mark=Mock(), match=lambda im: im,
            state=lambda im: im if im in ("busy", "ready") else "unknown",
            detect=lambda im: {"settled": True} if im == "ending" else None,
            stats=lambda a: a, signature=lambda a: a["loop"], active=lambda a: a["keys"],
        ))

    def frame(self,kind='state'):
        self.reads.append(self.clock.t)
        return self.screen(self.clock.t)

    def campaign(self, next_loop):
        before = dict(loop=5, keys="WE", ButtonData={})
        self.g.snapshot = Mock(return_value=dict(before, loop=next_loop))
        planner = SimpleNamespace(decide=lambda a: self.plan.copy())
        with patch.dict(sys.modules, {"live_policy": planner}):
            return tas_play.campaign(self.g, before, limit=1)

    def test_normal_defers_first_read_until_near_completion(self):
        self.assertFalse(self.g.run_loop(self.plan))
        self.assertGreaterEqual(self.reads[0], self.plan["seconds"] - 3)
        self.assertLess(self.reads[0], 45)
        self.assertGreaterEqual(self.reads[-1], 45)
        self.assertEqual(self.g.frame_calls, len(self.reads))
        resume = [c.kwargs for c in self.g.events.call_args_list if c.args[0] == "read_resume"]
        self.assertEqual([r["reads"] for r in resume], [0])
        self.assertEqual([c.args[0] for c in self.g.tap.call_args_list], ["SPACE"])

    def test_forecast_is_only_applied_when_busy_near_finish(self):
        steps = [("W", False)] * 30
        self.g.forecast_plan.return_value = (steps, "W" * 30)
        entered = []
        self.g.enter = lambda keys: entered.append((self.clock.t, keys))
        self.assertFalse(self.g.run_loop(self.plan, a={"loop": 5}))
        self.assertEqual([keys for _, keys in entered], [steps])
        self.assertGreaterEqual(entered[0][0], self.reads[0])
        self.assertGreaterEqual(self.reads[0], 41)
        self.assertLess(entered[0][0], 45)
        self.assertEqual(self.g.period, .023)

    def test_ready_before_preview_never_receives_editor_keys(self):
        self.screen = lambda t: "ready"
        self.g.forecast_plan.return_value = ([("W", False)], "W")
        self.assertFalse(self.g.run_loop(self.plan, a={"loop": 5}))
        self.g.enter.assert_not_called()
        self.assertIsNone(self.g.pending)

    def test_already_ready_is_accepted_after_one_completed_loop(self):
        self.screen = lambda t: "ready"
        self.assertEqual(self.campaign(6), "demo")
        self.g.snapshot.assert_called_once()
        self.assertGreaterEqual(self.reads[0], 42)

    def test_missed_go_cannot_count_as_a_completed_loop(self):
        self.screen = lambda t: "ready"
        with self.assertRaisesRegex(tas_io.Stop, "Loop counter"):
            self.campaign(5)
        self.g.snapshot.assert_called_once()
        self.assertNotIn("result", [c.args[0] for c in self.g.events.call_args_list])
        self.assertEqual(self.g.tap.call_count, 1)

    def test_f7_stops_during_deferred_wait(self):
        def interrupt():
            if self.clock.t >= 5:
                raise tas_io.Stop("F7 stop")
        self.g.check = interrupt
        with self.assertRaisesRegex(tas_io.Stop, "F7 stop"):
            self.g.run_loop(self.plan)
        self.assertLess(self.clock.t, 5.1)
        self.assertFalse(self.reads)

    def test_tutorial_stops_at_panel_seven(self):
        self.screen = lambda t: "busy" if t < 56 else "panel7"
        self.assertFalse(self.g.run_loop(dict(self.plan, phase="tutorial", seconds=56)))
        self.assertGreaterEqual(self.reads[0], 53)
        self.assertGreaterEqual(self.reads[-1], 56)
        self.assertLess(self.clock.t, 57)

    def test_tutorial_panel_already_visible_on_first_poll(self):
        self.screen = lambda t: "panel7"
        self.assertFalse(self.g.run_loop(dict(self.plan, phase="tutorial", seconds=56)))
        self.assertEqual(len(self.reads), 2)  # state, then panel confirmation

    def test_unexpected_screen_read_during_wait_reports_error(self):
        def stray_read():
            if self.clock.t >= 2 and not self.reads:
                self.g.frame()
        self.g.check = stray_read
        with self.assertRaisesRegex(tas_io.Stop, "Unexpected frame read"):
            self.g.run_loop(self.plan)

    def test_final_watches_for_early_ending_and_confirms_it(self):
        self.screen = lambda t: "busy" if t < 2 else "ending"
        self.assertTrue(self.g.run_loop(dict(self.plan, final=True)))
        finish = [c.kwargs for c in self.g.events.call_args_list if c.args[0] == "finish"]
        self.assertEqual(len(finish), 1)
        self.assertLess(finish[0]["at_ns"], 3_000_000_000)
        self.assertGreater(finish[0]["verified_ns"], finish[0]["at_ns"])

    def test_validated_long_final_resumes_before_ending(self):
        self.screen = lambda t: "busy" if t < 235 else "ending"
        plan = dict(self.plan, seconds=240, final=True,
                    checkpoints=[{"name":"Ending 3","at":240}])
        self.assertTrue(self.g.run_loop(plan))
        self.assertGreaterEqual(self.reads[0], 210)
        self.assertLess(self.reads[0], 211)
        marks = [c.kwargs for c in self.g.events.call_args_list if c.args[0]=="finish"]
        self.assertEqual(len(marks), 1)
        self.assertTrue(235e9 <= marks[0]["at_ns"] < 236e9)
        self.g.forecast_plan.assert_not_called()

    def test_wrong_ending_time_keeps_continuous_monitoring(self):
        self.screen = lambda t: "busy" if t < 3 else "ending"
        plan = dict(self.plan, seconds=240, final=True,
                    checkpoints=[{"name":"Ending 3","at":280}])
        self.assertTrue(self.g.run_loop(plan))
        self.assertLess(self.reads[0], 1)

    def test_legacy_polling_still_rejects_missed_go_promptly(self):
        self.g.defer_reads = False
        self.screen = lambda t: "ready"
        with self.assertRaisesRegex(tas_io.Stop, "confirm GO"):
            self.g.run_loop(self.plan)
        self.assertLess(self.clock.t, 9)


if __name__ == "__main__":
    unittest.main()
