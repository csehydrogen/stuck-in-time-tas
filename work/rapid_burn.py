"""Offline phase four shortcut comparisons. Run python -B rapid_burn.py."""
import rapid_forest as rf
from fast_forest import replay, Trial
from tas_forest import EAST, SOUTH, FIRE, MANA, GUARD, level, parse
from collections import Counter

def burn(s,late=False):
    """Compare routes with the refill at either eastern stack or neither."""
    opts=[]
    stats=((2,2),(3,2),(1,2),(2,3),(3,3)) if late else ((2,2),(3,2),(4,2),(2,3),(3,3),(4,3))
    paths=('D'*11,'DDDDDDDDSEEWDDD')
    if late:paths+=('DDDDDDDDSEWDDD',)
    for b,m in stats:
        v=rf.stream(s,b,m)
        if not v:continue
        for path in paths:
            y=v.copy().run(path+'T'*10+'AA')
            if y.failed:continue
            for sp,add in ((4,0),(4,1),(3,0),(3,1),(5,0)):
                a=y.copy().stat(b+add,sp,99,'TER')
                for fill in ('','WWESS','WWEESS'):
                    z=a.copy().run(fill+'AAAWWWTTWW')
                    if z.failed:continue
                    q=z.run('EEESSSSSSA')
                    if not q.failed:
                        q=rf.hold(q,22)
                        opts.append(q)
                        if q.burns>=20:break
    return max(opts,key=lambda q:(q.burns+1.6*q.tails)/(q.ticks+70),default=None)

def pick(s,rod=55,crit=22,hth=10):
    if s['HandToHand']>=hth and 22<=s['RodentAffinity']<rod:
        q=burn(s)
        if q:return q,'critters'
    return rf.pick(s,rod=rod,crit=crit,hth=hth)

def pick_late(s,rod=55,crit=22,hth=10):
    """Hold the standard route through rodent 34 to retain crossing XP."""
    if s['HandToHand']>=hth and 35<=s['RodentAffinity']<rod:
        q=burn(s,late=True)
        if q:return q,'critters'
    return rf.pick(s,rod=rod,crit=crit,hth=hth)

def test(seed=124,planner=pick):
    from tas_forest_test import post_tutorial
    from tas_chain_test import PlannerMeter,ff_xp
    from tas_forest import skilllevel
    import random
    r=random.Random(seed);s=post_tutorial()
    meter=PlannerMeter();sec=Counter();p4=0
    for n in range(800):
        meter.start()
        z,k=planner(s,rod=55,crit=22,hth=10)
        meter.record(k,dict(keys=z.keys))
        g=level(s[GUARD,'R'])
        s,z=replay(s,z.keys,lambda:round(r.uniform(14,26)))
        s['SpiritControl','xp']+=ff_xp(z)
        s['SpiritControl']=skilllevel(s['SpiritControl','xp'])
        if g>=15 and z.talks:s['RodentCape']=1
        sec[k]+=z.ticks/60
        if k=='critters':p4=n+1
        if not n%100:print(n,k,round(sum(sec.values())),s['RodentAffinity'],s['CritterAffinity'],z.heart,z.burns,flush=True)
        if g>=20 and z.talks:
            print('End',n+1,'game',round(sum(sec.values())),s['RodentAffinity'],s['CritterAffinity'],s['HandToHand'],'P4',p4,round(sec['critters']),meter.records['critters'],flush=True)
            return
    raise RuntimeError('No viable handoff')
if __name__=='__main__':
    test(planner=rf.pick)
    test()
    test(planner=pick_late)
