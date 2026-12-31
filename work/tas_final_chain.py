"""In-memory projection from a synthetic city checkpoint. Never installs a save."""
import tas_chain_test as sim
import tas_late as l
import tas_city as c
import tas_io as io
from collections import Counter
from time import perf_counter
import re
def advance(a,pre,j,roll):
    # Infer the consequences of executed actions only. No event flags are
    # assumed during the live run. Its next decision reads game observations.
    rows={(int(v['X']),int(v['Y'])):v for col in ('ElementData','TerrainData')
        for v in a[col] if bool(l.t.elements.get((v['X'],v['Y'])))==(col=='ElementData')}
    z=c._simulate(a,pre['keys'])
    assert not z.failed and z.pos==l.CH,(z.failed,z.pos)
    for (point,key),n in j.used.items():
        z.used[point,dict(C='C',I='E',F='T',S='R')[key]]+=n
    sim.city_xp(a,rows,z,roll,True)
    for p,n in j.book_spend.items():rows[p]['Xtra']+=n
    a['PlayerData']['MountainMapResearch']=j.research
    if j.fuse:a['PlayerData']['EndCristal01']=True

def run(start=876,label='def',roll=20,limit=22):
    a=sim.load_checkpoint(start,label)
    t=0;last='';out=[];inputs=0
    for i in range(limit):
        now=perf_counter()
        early=c.choose(a)
        if early:
            print('Back to training:', early['action']);break
        z=c.castle_prefix(a)
        plan=l.choose(a,z,diagnostic=True)
        j=plan.pop('_projection')
        assert j.nch>0
        steps=io.changes(last,plan['keys'])
        assert io.apply_fake(last,steps)==plan['keys']
        last=plan['keys']
        input_sec=.02*(len(steps)+sum(k==prev or prev=='BACK' or ten!=old for (k,ten),(prev,old) in zip(steps[1:],steps)))
        t+=plan['seconds'];inputs+=input_sec
        print('MODEL',i+1,plan['action'],plan['seconds'],'s, input',round(input_sec,1),'s,',len(steps),'taps,',plan['chancellor'],'kills',j.chats,'talks',j.research,'books',plan['hp'],'HP',plan['mana'],'mana',plan['stats'],'at',j.p,'CPU',round(perf_counter()-now,2),flush=True)
        out.append(plan)
        if plan.get('final'):
            assert j.bosses is not None and j.love and l.KING in j.defeated and j.p==l.FIRE and last.endswith('E')
            print('Modeled ending, game seconds',round(t,1),'typing seconds',round(inputs,1))
            return out
        advance(a,z,j,roll)
    raise ValueError('Synthetic chain did not reach final screen forecast')
if __name__=='__main__':
    import sys
    run(*([int(sys.argv[1]),sys.argv[2],int(sys.argv[3])] if len(sys.argv)>3 else []))
