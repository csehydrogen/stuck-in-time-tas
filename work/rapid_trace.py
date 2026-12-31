"""Check the final program against the forecast and count its ticks by activity."""
import json,sys,collections
import rapid_sim as sim, rapid_finish as finish, tas_late as late, rapid_castle as castle
from math import isclose

def trace(name):
    p=sim.OUT/('Ending3-'+name)
    seq=json.loads(p.with_suffix('.jsonl').read_text(encoding='utf-8').splitlines()[-1])
    a=sim.tt.load_checkpoint(seq['loop']-1,name)
    v=sim.city.view(a)
    z=castle.Route(v)
    for key in (seq['keys'] if not name.startswith("final") else ""):
        if z.pos==castle.CH:break
        z.go(key)
        if z.failed:break
    if not name.startswith('final'):
        assert z.pos==castle.CH and not z.failed
        pre=sim.c._report(z)
        pre['_purchased_life']=int(z.used[sim.c.LIFE,'E'])
    orig=late.Journey.act
    def logged(j,ch,*args,**kwargs):
        if not hasattr(j,'counter'):
            j.counter=collections.Counter()
            j.cross={}
        t=j.time
        orig(j,ch,*args,**kwargs)
        nticks=round((j.time-t)*60)
        if j.p==late.ALT and ch=='R' and j.h+1 in {5,10,50,100,235,360,380}:
            j.cross[j.h+1]=round(j.time,3)
        what='nec' if j.p==late.NEC and ch=='R' and j.stage=='Necromancer' else 'ch' if j.p==late.CH and ch=='T' else 'other'
        j.counter[what+'_ticks']+=nticks
        j.counter[what+'_steps']+=1
        if nticks==1:j.counter[what+'_one']+=1
    late.Journey.act=logged
    try:
        if name.startswith("final"):
            import fast_sim as old
            z,_,plan,_=old.select(a,**old.PROFILE)
        else:
            plan=finish.choose(a,pre,diagnostic=True)
    finally:
        late.Journey.act=orig
    assert plan['keys']==seq['keys'] and plan['final']
    j=plan['_projection']
    assert seq['checkpoints']==j.checkpoints
    assert isclose(sum(j.counter[k] for k in j.counter if k.endswith('_ticks'))/60+j.checkpoints[0]['at'],plan['seconds'],abs_tol=.01)
    return dict(seed=name,stage=j.checkpoints,arrivalHeart=z.heart,Heart=j.cross,counts=dict(j.counter),steps=len(plan['keys']),nch=j.nch,refills=j.refills,trips=j.trips,heals=j.heals,at=plan['seconds'],policy=type(j).__name__)
if __name__=='__main__':
    for name in sys.argv[1:]:
        t=trace(name)
        print(name,t['Heart'],t['counts'],t['policy'],t['at'])
        (sim.OUT/('Ending3-'+name+'-trace.json')).write_text(json.dumps(t,indent=2),encoding='utf-8')
