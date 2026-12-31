"""Offline save rotation tests for the foreground TAS. No game, desktop or game saves."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
import zlib
import os

import tas_io
from v0liveio import Live

class SaveRotationTests(unittest.TestCase):
    def setUp(self):
        self.path=Path(self.enterContext(TemporaryDirectory()))/'test.save'
        self.enterContext(patch.object(tas_io, 'DEFAULT', self.path))
        self.enterContext(patch.object(tas_io, 'stats', lambda a:dict(loop=a['n'])))
        self.t=0.
        self.enterContext(patch.object(tas_io, 'time', SimpleNamespace(monotonic=lambda:self.t)))
        self.g=object.__new__(Live)
        self.g.saved=None
        self.g.events=Mock()
        self.g.tap=Mock()
        self.g.wait=self.tick
        self.g.check=Mock()
        self.g.idle=Mock()
        self.todo=iter([])

    def tick(self,t):
        self.t+=t
        task=next(self.todo,None)
        if task is not None:task()

    def put(self,n,**buttons):
        # Deliberately use independent fake saves, with known version timestamps.
        raw=json.dumps({'n':n,'ButtonData':buttons}).encode()+b'\0'
        self.path.write_bytes(zlib.compress(raw))
        os.utime(self.path,(1700000000+n,1700000000+n))

    def test_first_o_can_create_save(self):
        self.todo=iter([None,lambda:self.put(0)])
        self.assertEqual(self.g.snapshot()['n'],0)
        self.g.tap.assert_called_once_with('O')

    def test_rotation_during_stat_and_before_next_key(self):
        self.put(92)
        self.todo=iter([None,lambda:self.path.rename(self.path.with_suffix('.previous')),
                        None,lambda:self.put(92),lambda:self.put(93)])
        self.assertEqual(self.g.snapshot()['n'],93)
        self.g.tap.assert_called_once_with('O')
        self.g.events.assert_any_call('save_recovered',retries=2)
        self.path.rename(self.path.with_suffix('.old'))
        self.todo=iter([None,lambda:self.put(93),lambda:self.put(92),lambda:self.put(94)])
        self.assertEqual(self.g.snapshot()['n'],94)
        self.assertEqual(self.g.tap.call_count,2)

    def test_post_stat_rename_lock_incomplete_file_and_stale_version(self):
        self.put(92)
        ns=self.path.stat().st_mtime_ns
        self.todo=iter([lambda:self.put(93)])
        real=tas_io.read_snapshot
        with patch.object(tas_io,'read_snapshot',side_effect=[
                FileNotFoundError(),PermissionError(),ValueError(),zlib.error(),
                ({'n':92,'ButtonData':{}},ns,'old'),
                ({'n':93,'ButtonData':{}},ns+1000000000,'new')]):
            self.assertEqual(self.g.snapshot()['n'],93)
        self.g.tap.assert_called_once_with('O')
        self.assertEqual(real(self.path)[0],self.g.saved)

    def test_unavailable_before_o_does_not_allow_stale_state(self):
        self.g.last_save_ns=1700000000000000000
        with self.assertRaisesRegex(tas_io.Stop,'before O'):self.g.snapshot()
        self.g.tap.assert_not_called()
        self.assertLess(self.t,5.1)

    def test_stale_save_remains_fatal_after_one_normal_retry(self):
        self.put(91)
        with self.assertRaisesRegex(tas_io.Stop,'Missing fresh'):self.g.snapshot()
        self.assertEqual(self.g.tap.call_count,2)
        self.assertLess(self.t,10.3)
        self.assertIsNone(self.g.saved)

    def test_auto_repeat_still_stops_after_rotation(self):
        self.put(92)
        self.todo=iter([lambda:self.path.rename(self.path.with_suffix('.old')),
                        lambda:self.put(93,RepeatLast=True)])
        with self.assertRaisesRegex(tas_io.Stop,'AutoLoop'):self.g.snapshot()
        self.g.tap.assert_called_once_with('O')

    def test_stop_is_respected_while_waiting(self):
        self.put(92)
        self.g.wait=Mock(side_effect=tas_io.Stop('F7 stop'))
        with self.assertRaisesRegex(tas_io.Stop,'F7 stop'):self.g.snapshot()
        self.g.tap.assert_called_once_with('O')

if __name__=='__main__':unittest.main()
