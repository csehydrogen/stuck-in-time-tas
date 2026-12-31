"""Offline regression checks using archived game screenshots, not a live run."""
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
import json
import tas_play
from v0late_marker import detect
from tas_io import changes,apply_fake
from tas_ui import state
O=Path(__file__).resolve().parents[1]/'outputs'
D=O/'Ending3-v0-live'/'f'/'733'
def sample(k):
    with Image.open(D/(k+'.png')) as im:return np.asarray(im,dtype='int16')
class Recorded:
    def __init__(self,d):
        self.folder=d;self.journal=[]
    def __call__(self,event,**kw):self.journal.append((event,kw))
class Replay:
    def __init__(self,d,frames):
        self.events=Recorded(d);self.period=.33;self.frames=iter(frames);self.t=0
    def idle(self):pass
    def tap(self,key,hold):assert key=='SPACE'
    def frame(self,kind='state'):
        if kind=='state':self.t,self.im=next(self.frames)
        return self.im
    def wait(self,s):self.t+=s
    def perf_counter(self):return self.t
    def perf_counter_ns(self):return int(self.t*1e9)
def main():
    if not (D/'at1530s.png').is_file() or not (O/'Ending3-v0.1/seed124.jsonl').is_file():
        print("Skipped optional historical recording checks. Run tail_checks and recorder/ls_checks.py for portable tests.")
        return
    with TemporaryDirectory() as d:
        frames=[(1530,sample('at1530s')),(1541,sample('unclassified')),(1549,sample('story')),
          (1558,sample('latest')),(1560,sample('marker')),(1562,sample('end'))]
        assert state(frames[0][1])=='busy'
        assert detect(frames[-1][1])['settled']
        fake=Replay(Path(d),frames)
        with patch.object(tas_play,'time',fake):
            assert tas_play.Runner.run_loop(fake,dict(seconds=1464,final=True))
        last=next(q for k,q in fake.events.journal if k=='finish')
        assert last['at_ns']==1541*10**9 and last['verified_ns']==1562*10**9
        assert last['panel']['settled']
        print('Real archived ending frames and clock freeze passed.')
    text=''
    for line in (O/'Ending3-v0.1'/'seed124.jsonl').read_text(encoding='utf8').splitlines():
        plan=json.loads(line);expected=plan['keys']
        text=apply_fake(text,changes(text,expected))
        assert text==expected
    assert len(text)==25940
    print('All 733 input diffs match the v0.1 archive, including the 25940-action ending.')
if __name__=='__main__':main()
