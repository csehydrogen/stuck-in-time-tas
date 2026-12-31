"""Offline timing comparisons for prep through the first Chancellor kill."""
from sub_crates import (c,fc,Route,buy,sim,MINE,A,VILLAGERS,PAWN,MANA,SWORD,
                        CITY_ALTAR,SHIELD,ALTAR,CH,setup,market,road,attack)
import sub_crates as q, ten_royal as y, random, time
from collections import Counter
import math

def train(v,haggle=0,force=0,rate=.4):
    best=None
    for s in (3,4,5):
        for h in (4,5,6,7,8):
            if h+s>12:continue
            for n in (10,9):
                z=setup(v,h,s,n,wh=11,later=True)
                if not z:continue
                for job in (0,1):
                    a=market(z,True,job)
                    if not a or a.hp<=.5:continue
                    for equip in (True,False):
                        x=a.copy()
                        for k in (MANA,SWORD):
                            target=20 if (haggle>0 and k==MANA or haggle<0 and k==SWORD) else 10
                            nsp=(abs(haggle) if target==20 else 1) if v.lv(k,'R')<target else 0
                            if nsp:x.go(k,'R'*nsp)
                            if k==MANA:
                                buy(x,[MANA,MANA] if equip else [MANA]*3)
                            elif equip:
                                buy(x,[SWORD])
                        if equip and not x.sword or x.failed:continue
                        if not equip and x.big<2:continue
                        if force and not equip:continue
                        y=road(x)
                        if not y:continue
                        turns=sum(y.used[p,'C']+2*bool(y.used[p,'C']) for p in [(91,31),*( (92,k) for k in range(28,32))])
                        score=(15+rate*(turns-15)+3*min(1,y.used[MANA,'R'])+2*min(1,y.used[SWORD,'R'])+y.used[SWORD,'E']*(6 if v.lv(SWORD,'E')<11 else 3))/(y.ticks+150)
                        if not best or score>best[0]:best=score,y
    return best[1] if best else q.train(v,3)

def first(v):
    raw=[]
    for s in (3,4,5,6):
        for n in (10,9):
            for cut in (True,False):
                x=setup(v,0,s,n,cut)
                if not x:continue
                for barrel in (True,False):
                    z=market(x,barrel,0)
                    if z and z.gold>=2*(12-min(5,z.lv(MANA,'R')//10))+12-min(5,z.lv(SWORD,'R')//10):
                        buy(z,[MANA,MANA,SWORD])
                        z.go(A,'T')
                        if not z.failed and z.hp>.05 and z.bank()>1500:raw.append(z)
    return raw

def play(v,haggle=0,trigger=2,**opts):
    if v.xp(CH,'T') or v.lv(A,'T')>=5:return y.fast(v)
    if v.lv((92,31),'C')>=11:
        raw=first(v)
        if raw:
            z=y.throne.fast(v,raw)
            if z and z.used[CH,'T']>0:return z,'Chancellor'
        candidate=min(attack(v),key=lambda z:z.ticks,default=None)
        if candidate and candidate.heart>=trigger:
            return candidate,'Assassin'
    return train(v,haggle,**opts),'Boxes'

def run(policy=None,seed=124,start=797,label='tb0',end='first',verbose=0,**opts):
    import rapid_finish as ff
    rng=random.Random(seed)
    a=sim.load_checkpoint(start,label)
    r=lambda:round(rng.uniform(14,26))
    elapsed=0;groups=Counter();timer=time.perf_counter()
    for j in range(140):
        v=fc.view(a)
        z,k=policy(v) if policy else play(v,**opts)
        assert z and not z.failed and z.hp>.0 and z.mana>.0
        if verbose and (not groups[k] or j%10==0):
            print(j,k,z.heart,y.stat(z),round(elapsed),[v.lv(p,e) for p,e in [(MANA,'R'),(SWORD,'R'),((92,31),'C'),(A,'T'),(CH,'T')]],flush=True)
        if k=='Chancellor' and end=='first':break
        if k=='Stable':
            if end!='stable':
                pre=c._report(z)
                pre['_purchased_life']=z.used[q.LIFE,'E']
                p=ff.choose(a,pre,diagnostic=True)
                assert p['final']
                elapsed+=p['seconds']
            break
        elapsed+=z.ticks/60
        sim.city_xp(a,v.rows,z,r,True)
        groups[k]+=1
    print(seed,opts,j,k,round(elapsed,2),dict(groups),round(time.perf_counter()-timer,1),flush=True)
    return v,z,elapsed
