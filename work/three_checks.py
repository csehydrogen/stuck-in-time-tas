"""Check both Scarecrow cutoffs with a synthetic route and the real split exporter."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import tas_play as player
import live_policy as lp
import tas_standalone as app
from recorder import ls_splits as splits,ls_render,sidebar,ls_checks

class Playback:
    def __init__(self,folder,rows):
        self.rows=rows
        self.i=0
        self.clock=1000000000
        self.folder=folder
        self.events.__func__.folder=folder
        self.log=[]
        self.events('start')
        self.wait(62)
        self.events('clean_tutorial')
    def events(self,event,**kw):
        self.log.append(dict(event=event,qpc_ns=kw.pop('at_ns',self.clock),**kw))
    def select(self,a):
        p=self.rows[self.i]
        return dict(kind=p['kind'],phase=p['phase'],action=p['kind'],keys=p['keys'],seconds=54)
    def edit(self,a,k):
        assert k==self.rows[self.i]['keys']
        a['keys']=k
        self.wait(.25)
        return a
    def check(self):pass
    def idle(self):pass
    def wait(self,seconds):self.clock+=round(1e9*seconds)
    def frame(self):pass
    def run_loop(self,plan,a):
        self.events('play')
        self.wait(54)
        self.i+=1
        self.keys=plan['keys']
        return False
    def snapshot(self):
        return dict(loop=self.i,keys=self.keys,ButtonData={})
def test(rows,mode,expected):
    with TemporaryDirectory() as tmp:
        d=Path(tmp);g=Playback(d,rows)
        with patch.object(lp,'decide',g.select),patch.object(player,'active',lambda a:a['keys']),\
             patch.object(player,'stats',lambda a:a),patch.object(player,'signature',lambda a:a['loop']),\
             patch.object(player,'mark'),patch.object(player.time,'perf_counter_ns',lambda:g.clock):
            assert player.campaign(g,{'loop':0,'ButtonData':{}},through=mode)==mode
        assert g.i==expected and g.log[-1]['event']=='test_end'
        assert not g.preview_allowed({'phase':rows[g.i]['phase']})
        (d/'tas.jsonl').write_text('\n'.join(map(json.dumps,g.log)))
        (d/'sync.json').write_text('{"video_zero_qpc_ns":0}')
        data,states=ls_render.prepare(d)
        assert data['names']==['Tutorial','Rat Hunt','Scarecrow']
        assert data['times'][-1]==g.log[-2]['qpc_ns']
        assert data['times'][-1]-data['start']<app.duration_limit(mode)*1e9
        images=list(ls_render.generate(data,states,0,sidebar.iter_events(d),[0,65*60,g.clock*60//10**9]))
        assert all(len(b''.join(s))==512*1440*3 for s in images)
        assert len(set(item[0] for item in images))==3
        print('Boundary passed',mode,g.i,g.log[-1]['next_kind'],data['names'])
        ls_checks.check_flow(d/'flow',mode)
if __name__=='__main__':
    def phase_block(n,phase,kind):
        return [dict(phase=str(phase),kind=kind,keys='WDTTAAE') for _ in range(n)]
    data=(phase_block(78,1,'rats')+phase_block(23,3,'scarecrow')+
          phase_block(65,1,'rats')+phase_block(24,3,'scarecrow')+
          phase_block(14,4,'critters'))
    test(data,'three',190)
    test(data,'first',101)
    test(data[:15]+data[20:],'three',185)
