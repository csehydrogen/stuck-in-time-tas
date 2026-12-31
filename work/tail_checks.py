"""Exercise the real editor against an in-memory list with missed key edges.

Set TAS_TAIL_JOURNAL to the original optional tas.jsonl to replay that route.
The synthetic tests need neither game assets nor a gameplay recording.
"""
from pathlib import Path
from copy import deepcopy
import json,os,re,sys,unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from pilotcheck import KEYS
from tas_io import Stop,active

# Editing never checks an ending marker. Do not load the sprite reader.
with patch.dict(sys.modules, {"v0late_marker": SimpleNamespace(detect=None)}):
    import v0sync
    from v0sync import Sync,TAIL,remaining_edits

KEYNAME={v:'o_AL_'+k for k,v in KEYS.items()}

class Editor(Sync):
    archive_exact=False
    def __init__(self,seed,mode='pass'):
        self.events=Mock()
        self.a=deepcopy(seed)
        self.mode=mode
        self.n=0
        self.drops=0
    def move(self,*p):pass
    def idle(self):pass
    def snapshot(self):return deepcopy(self.a)
    def synced(self,steps,tail=False):
        self.n+=1
        self.lags=[0.]
        assert not tail or len(set(steps))==1
        arr=self.a['ActionListData']
        if self.mode=='stuck':return
        if self.mode=='lossy' and self.n%6==0 and len(steps)>1:
            self.drops+=1
            steps=steps[:-1]
        if self.mode=='progress':steps=steps[:1]
        for k,ten in steps:
            if k=='BACK':
                if arr:arr.pop()
                continue
            n=10 if ten else 1
            if arr and arr[-1]['Type']==KEYNAME[k] and arr[-1]['RepeatNumber']+n<=100:
                arr[-1]['RepeatNumber']+=n
            else:arr.append(dict(Type=KEYNAME[k],RepeatNumber=n))

class TailTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(v0sync, 'log'))
        self.seed={'ActionListData':[dict(Type=KEYNAME['W'],RepeatNumber=100) for _ in range(TAIL//100)]}
    def test_repeated_short_inputs_with_progress(self):
        target='W'*TAIL+'E'*620
        g=Editor(self.seed,'progress')
        self.assertEqual(active(g.edit(self.seed,target)),target)
        self.assertGreater(g.n,16)
    def test_permanent_stall_is_bounded(self):
        g=Editor(self.seed,'stuck')
        with self.assertRaisesRegex(Stop,'No progress'):g.edit(self.seed,'W'*TAIL+'D')
        self.assertEqual(g.n,16)
    def test_from_overlong_final_group(self):
        self.seed['ActionListData'].extend([dict(Type=KEYNAME['D'],RepeatNumber=16),dict(Type=KEYNAME['T'],RepeatNumber=30)])
        target='W'*TAIL+'D'*8+'T'*149+'A'*8+'E'*14
        g=Editor(self.seed)
        self.assertEqual(active(g.edit(self.seed,target)),target)
        self.assertEqual(remaining_edits(g.a,target),0)
    def check_lossy_recovery(self,route):
        self.assertEqual(len(route),24198)
        self.assertEqual(route[22893:22901],'D'*8)
        seed={'ActionListData':[]}
        for m in re.finditer(r'(.)\1*',route[:22893]+'D'*16+'T'*30):
            for pos in range(0,len(m[0]),100):
                seed['ActionListData'].append(dict(Type=KEYNAME[m[1]],RepeatNumber=min(len(m[0])-pos,100)))
        g=Editor(seed,'lossy')
        self.assertEqual(active(g.edit(seed,route)),route)
        self.assertGreater(g.drops,12)
        self.assertEqual(remaining_edits(g.a,route),0)
    def test_synthetic_long_recovery(self):
        # Reproduce the overlong D group at the same list length, followed by
        # a mix of single, x10 and split groups. This is not a playable route.
        start='W'*22893+'D'*8+'T'*149
        pattern='A'*8+'E'*12+'S'*3+'W'*11+'D'*9+'R'
        self.check_lossy_recovery((start+pattern*30)[:24198])
    def test_recorded_target(self):
        journal=os.environ.get('TAS_TAIL_JOURNAL')
        if not journal or not Path(journal).is_file():
            self.skipTest('Optional original TAS_TAIL_JOURNAL is not available')
        with Path(journal).open(encoding='utf8') as stream:
            decisions=[row['route'] for row in map(json.loads,stream) if row['event']=='decision']
        self.check_lossy_recovery(decisions[-1])

if __name__=='__main__':unittest.main()
