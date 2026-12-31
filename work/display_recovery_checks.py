"""Pure offline tests. No desktop, save, recording or game dependencies."""
import ast
from pathlib import Path
import unittest
from unittest.mock import patch

import tas_displays as screens

Q = (0, 0, 2560, 1440)
V = (2560, -220, 2560, 1440)
SMALL = (-1080, -476, 1080, 1920)
RESIZED = (0, 0, 2560, 1382)


class Stop(RuntimeError):
    pass


def method(filename, cls, name, namespace):
    # Load only the real decision method, without importing any live runner,
    # simulator, recording, or game-save modules.
    path = Path(__file__).with_name(filename)
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    owner = next(c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == cls)
    fn = next(f for f in owner.body if isinstance(f, ast.FunctionDef) and f.name == name)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), "exec"), namespace)
    return namespace[name]


def display(rect, virtual=False):
    return dict(rect=rect, virtual=virtual)


class Screen:
    def __init__(self, initial=Q, delay=.55):
        self.display = initial
        self.delay = delay
        self.t = 0
        self.interrupt = None
        self.held = set()
        self.left = False
        self.history = []
        self.park_xy = (initial[0]+2559, initial[1]+1439)
        self.alarm = self.next_park = 1
        self.client = lambda: RESIZED if self.t < self.delay else Q
        self.attached = lambda: ([display(SMALL)] if self.t < self.delay
                                 else [display(Q), display(SMALL)])

    def _require_focus(self):
        if self.interrupt is not None and self.t >= self.interrupt:
            raise Stop("Game lost focus")

    def _client_bounds(self):
        return self.client()

    def events(self, kind, **data):
        self.history.append((kind, data))

    def sleep(self, dt):
        self.t += dt

    def monotonic(self):
        return self.t

    def validate(self):
        ns = dict(Stop=Stop, time=self, target=screens.target,
                  virtual_mode=screens.virtual_mode, displays=screens.displays)
        recovery = method("tas_play.py", "Runner", "_display_changed", ns)
        self._display_changed = recovery.__get__(self)
        validate = method("tas_io.py", "Game", "_validated_box", ns)
        return validate(self, check_monitor=True)


class DisplayTests(unittest.TestCase):
    def setUp(self):
        self.s = Screen()
        self.enterContext(patch.object(screens, "_require_virtual", False))
        self.enterContext(patch.object(screens, "inventory", lambda: self.s.attached()))
        self.enterContext(patch.object(screens, "_geometry",
                                       lambda: [(str(i), m["rect"]) for i, m in enumerate(self.s.attached())]))

    def test_normal(self):
        self.s.delay = 0
        self.assertEqual(self.s.validate(), Q)
        self.assertFalse(self.s.history)

    def test_resize_waits_until_stable(self):
        for delay in (.55, 5):
            with self.subTest(delay=delay):
                self.s = Screen(delay=delay)
                self.assertEqual(self.s.validate(), Q)
                self.assertGreaterEqual(self.s.t, delay+.29)
                self.assertEqual(self.s.history[-1][0], "resize_recovered")

    def test_timeout(self):
        self.s.delay = 20
        self.assertRaisesRegex(Stop, "within 8s", self.s.validate)

    def test_focus_loss(self):
        self.s.interrupt = .2
        self.assertRaisesRegex(Stop, "lost focus", self.s.validate)

    def test_held_key_or_mouse(self):
        for mouse in (False, True):
            with self.subTest(mouse=mouse):
                self.s = Screen()
                self.s.left = mouse
                if not mouse:
                    self.s.held.add("W")
                self.assertRaisesRegex(Stop, "during input", self.s.validate)
                self.assertEqual(self.s.t, 0)

    def test_virtual_wins_over_identical_physical_resolution(self):
        self.s.attached = lambda: [display(Q), display(SMALL), display(V, True)]
        self.assertEqual(screens.target(), Q)
        screens.select_virtual()
        self.assertEqual(screens.target(), V)
        self.assertEqual(screens.displays(), [V, Q, SMALL])

    def test_missing_or_multiple_virtual_screens(self):
        screens.select_virtual()
        for count in (0, 2):
            with self.subTest(count=count):
                self.s.attached = lambda: [display(Q)] + [display(v, True) for v in (V, SMALL)[:count]]
                self.assertRaisesRegex(RuntimeError, f"found {count}", screens.target)

    def test_virtual_origin_change_waits_and_updates_parking(self):
        screens.select_virtual()
        self.s = Screen(V)
        self.s.attached = lambda: [display(Q, True), display(SMALL)]
        self.s.client = lambda: RESIZED if self.s.t < .55 else Q
        self.assertEqual(self.s.validate(), Q)
        self.assertEqual(self.s.display, Q)
        self.assertTrue(self.s.window_capture)
        self.assertEqual(self.s.park_xy, (2559, 1439))
        self.assertEqual((self.s.alarm, self.s.next_park), (0, 0))
        self.assertGreaterEqual(self.s.t, .84)
        self.assertEqual(self.s.history[-1][0], "resize_recovered")

    def test_physical_replacement_never_accepted(self):
        screens.select_virtual()
        for rect, other_virtual in ((V, False), (Q, False), (Q, True)):
            with self.subTest(rect=rect, other_virtual=other_virtual):
                self.s = Screen(V)
                self.s.client = lambda: rect
                self.s.attached = lambda: [display(rect)] + ([display(V, True)] if other_virtual else [])
                self.assertRaisesRegex(Stop, "within 8s", self.s.validate)
                self.assertEqual(self.s.display, V)
                self.assertNotIn("resize_recovered", [event for event, _ in self.s.history])


if __name__ == "__main__":
    unittest.main()
