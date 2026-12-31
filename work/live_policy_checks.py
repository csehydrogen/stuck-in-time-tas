"""Synthetic policy checks, plus optional regression tests on archived snapshots.

Run python -B live_policy_checks.py. The optional --full flag also checks
successive archived states and alternate final plans when fixtures exist.
"""
import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
from pilotcheck import read_snapshot

OUT=Path(__file__).resolve().parents[1]/'outputs'
LIVE=OUT/'Ending3-v0-live'
SLOTS={int(file.parent.name):file for file in sorted(LIVE.glob('*/[0-9][0-9][0-9]/before.save'))}
REFERENCE=OUT/'Ending3-v0.1/seed124.jsonl'
ARCHIVE={row['loop']:row for row in map(json.loads,REFERENCE.read_text(encoding='utf-8-sig').splitlines())} if REFERENCE.is_file() else {}


class PolicyTests(unittest.TestCase):
    """Check decision and preview logic without importing the game-data reader."""
    def setUp(self):
        self.state={'PlayerData':{'HasPassword':False}, 'SkillsData':{'Skills':{}}}
        self.rs=SimpleNamespace(c=SimpleNamespace(_report=Mock()),
            city=SimpleNamespace(_paths={'old':1}), PHASE={'rats':1,'Finish':19},
            select=Mock(return_value=(SimpleNamespace(ticks=120,failed=False),'rats',{'keys':'WTE'},None)))
        self.pipe=SimpleNamespace(preview=Mock(return_value=copy.deepcopy(self.state)))
        # Load a private copy so a test double cannot replace the real planner
        # when multiple suites or the chain simulation run in one process.
        spec=importlib.util.spec_from_file_location('_policy_test',Path(__file__).with_name('live_policy.py'))
        self.policy=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'wild_run':SimpleNamespace(setup=lambda **kw:{}),
                                    'rapid_sim':self.rs,'sub_pipe':self.pipe}):
            spec.loader.exec_module(self.policy)

    def test_decision_and_preview(self):
        original=copy.deepcopy(self.state)
        old_report=self.rs.c._report
        plan=self.policy.decide(self.state)
        self.assertEqual((plan['phase'],plan['keys'],plan['seconds'],plan['final']),('01','WTE',2.0,False))
        self.assertEqual(self.policy.predict(self.state,plan),'WTE')
        self.assertEqual(self.policy.predict(self.state,plan,lambda following:False),'')
        self.assertEqual(self.state,original)
        self.assertIs(self.rs.c._report,old_report)
        self.assertEqual(self.rs.city._paths,{'old':1})

    def test_no_preview_on_stale_plan_or_final(self):
        self.assertEqual(self.policy.predict(self.state,{'keys':'A'}),'')
        self.assertEqual(self.policy.predict(self.state,{'final':True}),'')
        self.pipe.preview.assert_not_called()

    def test_reject_incomplete_finish(self):
        end={'keys':'WE','checkpoints':[],'seconds':3,'final':True,'hp':1,'mana':1}
        self.rs.select.return_value=(None,'Finish',end,end)
        with patch.object(self.policy,'_shorter_finish',return_value=end):
            with self.assertRaisesRegex(ValueError,'incomplete'):
                self.policy.decide(self.state)
            end['checkpoints']=[{'name':'Ending 3'}]
            self.assertTrue(self.policy.decide(self.state)['final'])

    def test_wall_cost_prices_grouped_input(self):
        cost=self.policy._finish_cost
        self.assertLess(cost({'keys':'W'*10,'seconds':1}),cost({'keys':'WA'*5,'seconds':1}))


def check_finish(a, plan, full):
    from live_policy import _planning,_finish_cost,_shorter_finish,rs
    import neo_skip
    with _planning() as cfg:
        _, kind, _, original = rs.select(a, **cfg)
        assert kind == 'Finish' and original['keys'] == ARCHIVE[733]['keys']
        assert original['keys'][25155:25178] == 'SSSSSAASAAAAAAAAAAAAAWW'
        revised = _shorter_finish(a, original)
        assert revised['keys'] == plan['keys'] and revised['checkpoints'] == plan['checkpoints']
        assert plan['checkpoints'][1]['stats'] == [234,550,215]
        assert plan['checkpoints'][-1]['name'] == 'Ending 3'
        assert (len(plan['keys']), revised['input_taps']) == (24197,5972)
        assert _finish_cost(revised) < _finish_cost(original)
        assert revised['hp'] >= 8 and revised['mana'] >= 2500
        late = revised['_projection']
        assert late.fuse and late.love and rs.late.KING in late.defeated and late.p == rs.late.FIRE
        assert 'OldManGate' not in late.passages and not late.used[(54,50),'C']
        print('Final taps and estimated wall seconds',
              [(p['input_taps'], round(_finish_cost(p))) for p in (original, revised)], flush=True)
        if full:
            # Simulate an unsafe first profile, a slower option and no viable option.
            second = neo_skip.trial(a,late.z,type(late),234,230,550,640)
            unsafe = copy.copy(late)
            unsafe.hp = 1
            with patch.object(neo_skip,'trial',side_effect=[unsafe,second]):
                assert _shorter_finish(a,original)['_projection'] is second
            slow = copy.copy(late)
            slow.time += 1000
            with patch.object(neo_skip,'trial',side_effect=[slow,None]):
                assert _shorter_finish(a,original) is original
            with patch.object(neo_skip,'trial',side_effect=rs.late.Budget('unsafe')):
                assert _shorter_finish(a,original) is original
            assert rs.select(a, **cfg)[3]['keys'] == original['keys']


def check(n,path,full):
    from live_policy import decide,predict
    a=read_snapshot(path)[0]
    saved=copy.deepcopy(a)
    expect=ARCHIVE[n]
    plan=decide(a)
    if n!=733:
        assert plan['keys']==expect['keys'],(n,plan['kind'],len(plan['keys']),len(expect['keys']))
    assert plan['kind']==expect['kind'] and plan['final']==(n==733)
    assert int(plan['phase'])==expect['phase']
    assert saved==a
    if n==733:
        check_finish(a,plan,full)
        assert predict(a,plan)==''
        assert saved==a
    if full and n<733:
        old=copy.deepcopy(plan)
        predicted=predict(a,plan)
        assert a==saved and plan==old
        assert decide(a)==plan
        post=read_snapshot(path.with_name('after.save'))[0]
        real=decide(post)
        assert real['kind']==ARCHIVE[n+1]['kind']
        print(n,plan['kind'],len(plan['keys']),len(predicted),real['keys']==predicted,flush=True)
        return int(bool(predicted)),int(real['keys']==predicted)
    return (0,0)

class ArchivedPolicyTests(unittest.TestCase):
    full=False

    @unittest.skipUnless(SLOTS and ARCHIVE,'Optional snapshots and seed124 reference are not included')
    def test_archived_states(self):
        counts=[]
        for n,path in sorted(SLOTS.items()):
            with self.subTest(loop=n):
                if self.full and n<733 and not path.with_name('after.save').is_file():
                    self.skipTest('Optional after.save is missing')
                counts.append(check(n,path,self.full))
        print('Validated snapshots',len(counts),'predicted',sum(x for x,y in counts),'correct guesses',sum(y for x,y in counts))


if __name__=='__main__':
    ArchivedPolicyTests.full='--full' in sys.argv
    unittest.main(argv=[arg for arg in sys.argv if arg!='--full'])
