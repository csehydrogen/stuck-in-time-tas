"""Offline early-game route planner. All routes use regular actions and the
same fast_forest.replay XP projection. No live save, game UI or keyboard.
Run from work: python -B -c "import rapid_forest as r; r.trial(124)".
"""
from math import ceil
from collections import Counter
from tas_forest import (SOUTH, EAST, WEST, MANA, FIRE, SC, BOTTLE, GUARD,
                        ELDER, BEAST, score, level, skilllevel, parse, start,
                        farmstart, train_fisher, train_sc, eastfarm)
from fast_forest import Trial, replay
import fast_forest as ff


def stream(s,b,m):
    """Buy Heart before other stats, then use the shortest safe exit.

    The direct path saves a trip back to the northern fireflies. Fall back
    to the split rat fights until the complete first nest is affordable.
    """
    h=score(10*(150+15*s['RodentAffinity'])+150)-b-m
    if h<0:return
    z=Trial(s).run('WD'+'T'*10+'AAESS')
    if not z.failed and z.pts>=b+m:
        z.stat(b,m,h,'RTE')
        for path in ('DSTSS','WWEDSSSTSS','WWEEDSSSTSS'):
            y=z.copy().run(path)
            if not y.failed:
                while y.mana<y.mx-75 and y.used[SOUTH,'E']<3:
                    y.run('E')
                    if y.failed:break
                if not y.failed:return y
                break
    v=start(s,10,b,h,m)
    if v:
        v.__class__=Trial
        return v
def hold(y,maximum=24):
    """Keep the longest affordable set of repeated interactions."""
    if not y or y.failed:return
    y.run('E'*int(maximum))
    if y.failed:y=Trial(y.s).run(y.keys)
    return y
def fastfarm(s,w=1):
    """Compare a second pair of critters against burning more rats.

    The first pair is on the way to the mana refill. The second pair
    requires a detour and a larger health budget.
    """
    opts=[]
    for b,m in ((1,2),(2,2),(3,2),(4,2),(3,3),(4,3),(2,3),(2,1)):
        y=stream(s,b,m)
        if not y:continue
        y.run('DDDDDDDDSEEWDDD'+'T'*10+'AA')
        if y.failed:continue
        for sp,add in [(4,0),(4,1),(4,2),(3,0),(3,1),(5,0)]:
            z=y.copy().stat(b+add,sp,99,'TER').run('WWEESSAAAWWWTTWW')
            if z.failed:continue
            a=z.copy().run('EEESSSSSSA')
            if not a.failed:opts.append(hold(a,22))
            if not s['EatThem']:continue
            for healing in (False,True):
                a=z.copy()
                if healing:
                    a.run('TEE')
                    if a.failed:continue
                    a.run('T'*max(0,ceil((20-a.hp)/2)))
                else:a.run('E')
                a.go((70,50),'TT',MANA)
                if not healing:a.run('EE')
                a.go(FIRE)
                if not a.failed:opts.append(hold(a,24))
    return max(opts,key=lambda t:(w*t.tails+t.burns)/(t.ticks+70),default=None)
def race_sc(s):
    """Take the key directly and divide training across two refills."""
    opts=[]
    for b,m in ((4,2),(4,3),(3,2),(3,3),(2,2),(2,3),(1,2)):
        z=stream(s,b,m)
        if not z:continue
        z.go((57,55),'T',WEST,'EEE',(54,53)).stat(0,m,30,'R')
        if z.failed:continue
        z.go((52,48),'EEE',SC)
        if z.failed:continue
        for pre in range(6):
            y=z.copy().go('E'*pre,(60,46),'EEE',SC)
            if y.failed:continue
            y=hold(y,10-y.trained)
            if y.trained:opts.append(y)
    return min(opts,key=lambda z:(z.ticks+120)/z.trained,default=None)

def sprint_guards(s):
    """Trade three bats for potions. Compare shield detours before and
    after the wine chest and rank approaches by conversations per second.
    """
    opts=[]
    for b,m0 in ((3,2),(4,2),(4,3),(3,3),(2,3)):
        a=stream(s,b,m0)
        if not a:continue
        a=Trial(s).run(a.keys[:-1]).go((57,55),'T',SOUTH,'EE')
        a.run('DDDDWWESSDDDDS EEWDDD'+'T'*10+'AA')
        if a.failed:continue
        for h in range(9,0,-1):
            for m in (5,6,7):
                z=a.copy().stat(99,m,h,order='ERT').run('WWEESSAAAWWWTTWW')
                z.go('E',(70,50),'TT',MANA,'EE',(67,46)).stat(99,m,h,'ERT')
                if z.failed:continue
                z.go((66,46),'E',(65,45),'TTT',(60,46),'EEE',(52,48),'EEE',ELDER,'EEE')
                if z.failed:continue
                for early in [False,True]:
                    y=z.copy()
                    if early:y.go((53,56),'TT',(52,58),'E')
                    y.go((57,60),'E',(59,68),'EE',BOTTLE,'E',(59,68),'E',(57,60),'E')
                    if not early:y.go((52,58),'E',(53,56),'TT')
                    y.go((54,53)).stat(99,m,h,'ERT')
                    y.go(WEST,'TEE')
                    if not y.failed and y.hp<24:y.go('T'*ceil((24-y.hp)/2))
                    y.go(BEAST,'T',(48,48),'EEE',GUARD)
                    if not y.used[BEAST,'T']:continue
                    while not y.failed and y.talks<35:
                        t=y.copy().run('R')
                        if t.failed:break
                        y=t
                    rank=3 if y.talks else 2 if y.used[(48,48),'E'] else 1
                    if y.failed:y=Trial(s).run(y.keys)
                    opts.append((rank,(y.talks+2)/(y.ticks+120)*(1 if y.hp>=.75 else .70),y))
    return max(opts,key=lambda item:item[:2])[2] if opts else ff.elder_west(s) or ff.west(s)

def rats(s):
    return farmstart(s)
def pick(s,rod=50,crit=20,hth=9):
    """Map the parsed, in-memory forest state to a route and phase name."""
    if s['RodentAffinity']<18:return rats(s),'rats'
    if not s['EatThem']:
        p=train_fisher(s)
        if p:return p,'fisher'
    if s['HandToHand']<hth:
        p=race_sc(s) or train_sc(s)
        if p:return p,'scarecrow'
        return rats(s),'rats'
    if s['RodentAffinity']>=rod and s['CritterAffinity']>=crit:
        z=sprint_guards(s)
        if z:return z,'guards' if z.talks else 'elder'
    w=1.6 if s['RodentAffinity']<rod else 30
    z=fastfarm(s,w) or eastfarm(s) or rats(s)
    return z,'critters'

def trial(seed=-1,save='',opts=None):
    import tas_chain_test as tt
    import random,time
    a,rows=tt.initial();s=parse(a)
    rng=random.Random(seed)
    roll=20 if seed<0 else lambda:round(rng.uniform(14,26))
    st=time.perf_counter();t=0;prev=''
    meter=tt.PlannerMeter()
    for i in range(800):
        meter.start()
        z,kind=pick(s,**(opts or {}))
        meter.record(kind,dict(keys=z.keys))
        g=level(s[GUARD,'R'])
        s,z=replay(s,z.keys,roll)
        if not i%75 or prev!=kind:print(i,kind,round(t),s['RodentAffinity'],s['CritterAffinity'],s['HandToHand'],z.heart,z.body,z.spirit,z.tails,z.burns,round(time.perf_counter()-st,1),flush=True)
        prev=kind
        s['SpiritControl','xp']+=tt.ff_xp(z)
        s['SpiritControl']=skilllevel(s['SpiritControl','xp'])
        if g>=15 and z.talks:s['RodentCape']=1
        tt.update_forest(a,rows,s,z)
        t+=z.ticks/60
        if g>=20 and z.talks and z.loot['booze']:
            a['PlayerData']['HasPassword']=True
            r=sum(meter.records.values(),Counter())
            elapsed=t+r['units']*.02+r['wall']+.75*(i+1)+57.575
            if save:tt.save_checkpoint(a,i+1,elapsed,save)
            print('handoff',i+1,round(t),s['RodentAffinity'],s['CritterAffinity'],s['HandToHand'],round(elapsed),'total',round(time.perf_counter()-st,1),flush=True)
            return a
    raise RuntimeError('No handoff')
