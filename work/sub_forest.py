"""Offline forest policies. Use pick_late(s, 40, 14, 7) and replay(s, keys, roll).
All coordinates, inventory, skill gains and timings are simulated from the supplied
state. The optional trial uses only the synthetic post-tutorial data.
"""
import tas_forest as f
import rapid_forest as rf
from fast_forest import Trial
from leap_forest import east_sc

def consume(y):
    if y.failed:return
    n=y.loot['rats']+y.loot['tails']
    for _ in range(n):
        if y.mana<=200/(1+f.level(y.s[f.FIRE,'E']+y.x[f.FIRE,'E'])/20)**.8+2:break
        y.run('E')
    return y

def farm(s):
    """Burn part of the initial haul, then buy Heart at the second altar."""
    r=s['RodentAffinity']
    options=[]
    for b,m in [(1,2),(2,2),(3,2),(1,3),(2,3),(3,3),(4,3),(4,2)]:
        z=rf.stream(s,b,m)
        if not z:continue
        for n in ([0,7,10] if r>=33 else [0,3,6]):
            y=z.copy().run('DDDDDS'+'E'*n+'DDD')
            if y.failed:continue
            if y.mana<580:y.run('E')
            if y.mana<370:y.run('E')
            y.run('WDDD'+'T'*10+'AA')
            if y.failed:continue
            for add in [0,1,2] if r<38 else [0,1]:
                for m2 in ([3,4,5] if r<36 else [3,4]):
                    q=y.copy().stat(b+add,m2,99,'TER')
                    if q.failed:continue
                    if q.mana<640:q.run('WWEE'+'SS')
                    else:q.run('WWESS')
                    a=q.run('AAAWWWTTWW')
                    if a.failed:continue
                    while not a.failed and a.mana<a.mx-85 and a.used[f.MANA,'E']<3:a.run('E')
                    out=consume(a.run('SSSSSSA'))
                    if out:options.append(out)
    return max(options,key=lambda y:(y.burns+1.5*y.tails)/(y.ticks+70),default=None)

def pick_late(s,rod=56,crit=21,hth=11,first=8,potion_target=2):
    a=s['RodentAffinity']
    if a<21:return early(s),'rats'
    if a>=min(rod,46) and not s['EatThem']:
        z=rf.train_fisher(s)
        if z:return z,'fisher'
    if s['HandToHand']<min(first,hth):
        z=east_sc(s)
        if z:return z,'scarecrow'
        return early(s),'rats'
    if a>=rod and s['CritterAffinity']>=crit:
        if s['HandToHand']<hth:
            z=east_sc(s)
            if z:return z,'scarecrow'
        if s['PotionAffinity']<potion_target:
            e=potions(s) or potion(s)
            if e:return e,'elder'
        from return_guard import guard
        q=guard(s) or rf.sprint_guards(s)
        if q:return q,'guards' if q.talks else 'elder'
    z=farm(s) or surge(s) or rf.fastfarm(s,1.6) or f.eastfarm(s)
    if z and z.tails:return z,'critters'
    return early(s),'rats'


def early(s):
    """Split the first rat stack around one or two early purchases of Heart."""
    if s['RodentAffinity']<4:return rf.rats(s)
    a=s['RodentAffinity']
    opts=[]
    for n in ([3,4,5,6,7] if a>=12 else [2,3,4]):
        z=Trial(s).run('WD'+'T'*n+'AAESS')
        if z.failed:continue
        for b,m in [(1,1),(1,0),(0,1),(0,0)]:
            if not b and a<12:continue
            y=z.copy().stat(b,m,max(0,z.pts-b-m),'RTE').run('WWEDD')
            if y.failed:continue
            for count in ([10] if a>=11 else [10,9,8,7,6,5]):
                v=y.copy().run('T'*(count-n)+'AAESS')
                if v.failed:continue
                for m2 in (1,2,3):
                    q=v.copy().stat(b,m2,max(0,v.heart+v.pts-m2+m),'RE')
                    q.run('DSTSS')
                    if q.failed:continue
                    while q.mana<q.mx-100 and q.used[f.SOUTH,'E']<3 and not q.failed:q.run('E')
                    q.run('DDDDDS')
                    if q.failed:continue
                    if (q.mana-1)>count*200/(1+f.level(s[f.FIRE,'E'])/20)**.8:
                        opts.append(consume(q))
                    else:
                        while not q.failed and q.mana>200/(1+f.level(s[f.FIRE,'E']+q.x[f.FIRE,'E'])/20)**.8+max(116,4*65/(1+f.level(s[(68,56),'C'])/20)**.8) and q.loot['rats']:
                            q.run('E')
                        if q.loot['rats']:
                            q.run('DDDE')
                            if not q.failed and q.mana<q.loot['rats']*200/(1+f.level(s[f.FIRE,'E'])/20)**.8+3*75/(1+f.level(s[(68,56),'C'])/20)**.8:q.run('E')
                            q.run('AAA')
                        q=consume(q)
                        if q and q.burns:opts.append(q)
                if count>=9:break
    z=max((x for x in opts if x and not x.failed and x.burns),key=lambda q:q.burns/(q.ticks+80),default=None)
    if not z or a<11:
        q=rf.rats(s)
        if not z or q.burns/(q.ticks+80)>z.burns/(z.ticks+80):return q
    return z


def surge(s):
    """Try the wood pile and a partial eastern nest until two tails are affordable."""
    opts=[]
    for b,m in ((4,2),(4,3),(3,2),(3,3),(5,2),(5,3)):
        y=rf.stream(s,b,m)
        if not y:continue
        for wood in [0,1]:
            z=y.copy().run(('DDDDWWESS' if wood else 'DDDD')+'DDDDS')
            if z.failed:continue
            z.run('EEWDDD')
            for n in (10,8,6,4):
                q=z.copy().run('T'*n+'AA')
                if q.failed:continue
                # Keep two stat points for Body after buying Spirit and Heart.
                for m2 in (3,4):
                    u=q.copy().stat(99,m2,max(0,q.heart+q.pts-2-(m2-m)),'ERT').run('WWEESSAAAWWW')
                    if u.failed:continue
                    for nt in (2,1,0):
                        v=u.copy().run('T'*nt+'WWEEESSSSSSA')
                        if v.failed:continue
                        v=consume(v)
                        if v and v.burns and not v.failed:opts.append(v)
                        if nt:break
                if opts and opts[-1].tails:break
    return max(opts,key=lambda t:(t.burns+4*t.tails)/(t.ticks+70) if t.tails else 0,default=None)


def replay(s,keys,roll=20):
    """As in the city simulation, potion levels are inferred from speech thresholds."""
    out,z=rf.replay(s,keys,roll)
    if z.used[f.ELDER,'R']:
        n=sum(f.level(out[f.ELDER,'R'])>=k for k in (8,20,35,47,56))
        out['PotionAffinity']=max(out['PotionAffinity'],n)
    return out,z

def potion(s):
    opts=[]
    for b in [2,3,4,5]:
        for m in [3,4,5,6]:
            z=rf.stream(s,b,m)
            if not z:continue
            z.go((57,55),'T',f.WEST,'EEE',(54,53)).stat(0,m,99,'R').go((52,48),'EEE',f.ELDER)
            if z.failed:continue
            for pre in [0,3,6]:
                y=z.copy().go('R'*pre)
                if pre and not y.failed:y.go((52,48),f.ELDER)
                if y.failed:continue
                while True:
                    t=y.copy().run('R')
                    if t.failed:break
                    y=t
                if y.used[f.ELDER,'R']:opts.append(y)
    return max(opts,key=lambda z:(z.used[f.ELDER,'R']+2)/(z.ticks+100),default=None)


def potions(s):
    """Trade cave bats and spend the potions on early training with the old man."""
    opts=[]
    for b,m in ((2,2),(3,2),(2,3),(3,3),(4,2)):
        z=rf.stream(s,b,m)
        if not z:continue
        z.run('DDDDDDDDSEEWDDD'+'T'*10+'AA')
        if z.failed:continue
        for hm,extra in [(4,1),(5,0),(4,0)]:
            y=z.copy().stat(b+extra,hm,99,'TER').run('WWEESSAAAWWWTTWWEEEWWWW')
            if y.failed:continue
            y.stat(0,hm+2,99,'ER').go((66,46),'E',(65,45),'TTT',(60,46),'EEE',(52,48),'EEE',f.ELDER,'EEE')
            if y.failed:continue
            while True:
                q=y.copy().run('R')
                if q.failed:break
                y=q
            opts.append(y)
    return max((q for q in opts if q.used[f.ELDER,'R']),key=lambda q:(q.used[f.ELDER,'R']+2)/(q.ticks+100),default=None)


def trial(seed=124,planner=None,start=0,stop=999,**kwargs):
    import time,random
    from tas_chain_test import PlannerMeter,ff_xp,load_checkpoint
    from tas_forest_test import post_tutorial
    from collections import Counter
    rng=random.Random(seed);rand=lambda:round(rng.uniform(14,26))
    meter=PlannerMeter();d=Counter();counts=Counter()
    s=f.parse(load_checkpoint(start,'mback56m1')) if start else post_tutorial()
    before=time.perf_counter()
    last=None
    for n in range(start,min(stop,880)):
        meter.start()
        z,k=(planner or pick_late)(s,**kwargs)
        meter.record(k,dict(keys=z.keys))
        g=f.level(s[f.GUARD,'R'])
        s,z=replay(s,z.keys,rand)
        d[k]+=z.ticks/60;counts[k]+=1
        if k!=last or not (n+1)%100:
            print('step',n+1,k,round(sum(d.values())),s['RodentAffinity'],s['CritterAffinity'],s['HandToHand'],z.heart,z.body,z.spirit,z.burns,z.tails,round(z.ticks/60,1),round(time.perf_counter()-before,2),flush=True)
        last=k
        s['SpiritControl','xp']+=ff_xp(z)
        s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
        if g>=15 and z.talks:s['RodentCape']=1
        if g>=20 and z.talks and z.loot['booze']:break
    r=sum(meter.records.values(),Counter())
    elapsed=sum(d.values())+r['units']*.02+r['wall']+.75*(n+1-start)+(57.575 if not start else 0)
    print('end',n+1,round(elapsed),round(elapsed/3600,3),counts,{k:round(v) for k,v in d.items()},round(time.perf_counter()-before,1),flush=True)
    return s

if __name__=='__main__':
    trial(rod=40,crit=14,hth=7)
