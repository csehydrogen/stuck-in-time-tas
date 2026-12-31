"""In-memory castle route alternatives. No live game state or UI calls."""
from collections import Counter
from math import ceil
from time import perf_counter
import rapid_castle as r
from rapid_castle import (c,fc,sim,Route,buy,A,CH,SEWER,MINE,VILLAGERS,PAWN,
                          CITY_ALTAR,PRIEST,SWORD,SHIELD,MANA,LIFE,SMITH,ALTAR)
ALT=(54,9)

def intro(v,h,s,n=10,wood=False):
    z=Route(v).go('WD'+'T'*10+'AASS')
    z.stats(b=99,s=s,h=h,order='ERT').go('DSTSS')
    if z.failed or z.spirit<s or z.heart<h:return
    if z.mana<350:z.go('E')
    z.go('DDDDWWESSDDDDS' if wood else 'DDDDDDDD')
    if z.mana<145:z.go('E')
    z.go('DDD'+'T'*n+'AA')
    if z.failed:return
    z.stats(b=99)
    # Avoid the four-step firefly detour when the nest has restored enough.
    if z.mana<265:z.go('WWEESS')
    z.go('AAAWWWTTWWDDDTTAAA')
    if z.failed:return
    z.go('E'*min(3,max(0,ceil((z.mx-125-z.mana)/445))))
    z.go('WWWW')
    if not z.failed:return z

def market(v,h,s,n,pace=None,barrel=False):
    z=intro(v,h,s,n)
    if not z:return
    z.stats(b=99,h=pace or h,order='RT')
    if barrel:z.go((66,46),'E')
    z.go(MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
    z.stats(b=99).go(VILLAGERS[1],'T',PAWN,'E',MANA)
    if not z.failed:return z

def candidates(v,fast=False):
    for n in (10,9):
        for s in (3,4,5,6,7):
            for h in (0,1,2,3,4,5,6,7,8):
                if s+h>11:continue
                for barrel in (False,True):
                    z=market(v,h,s,n,barrel=barrel)
                    if not z:continue
                    for items in ([MANA,MANA,SWORD],[MANA,SWORD],[MANA,MANA]):
                        if z.gold<sum(c.SHOP[t]-min(5,v.lv(t,"R")//10) for t in items):continue
                        y=buy(z.copy(),items)
                        if not y.failed:yield y.go(A,'T')

def demo(i=877,seed=124,limit=180,mode=None,label='mback56m1',step=10):
    import random
    a=sim.load_checkpoint(i,label)
    rng=random.Random(seed)
    roll=20 if seed<0 else lambda:round(rng.uniform(14,26))
    counts=Counter();secs=Counter();at=perf_counter()
    for j in range(limit):
        v=fc.view(a)
        z,k=(mode or simple)(v)
        assert z and not z.failed and set(z.keys)<=set('WASDTER'),(i,j,k,z.pos,z.failed)
        if not j%step or not counts[k]:
            print(j,k,(z.body,z.spirit,z.heart),round(z.hp,2),z.forge,z.shield,z.health,int(z.ticks/60),round(sum(secs.values())),v.lv(A,'T'),v.lv(CH,'T'),z.used[CH,'T'],v.lv((92,31),'C'),round(perf_counter()-at,1),flush=True)
        if k=='Stable':break
        sim.city_xp(a,v.rows,z,roll,True)
        counts[k]+=1;secs[k]+=z.ticks/60
    print(i,seed,int(sum(secs.values())),[(k,counts[k],round(t)) for k,t in secs.items()],flush=True)
    return a,z,k

def train(v):
    # Learn the four tiles required on the final approach. Turn around on
    # the nearest ordinary tile at both ends instead of the outer two barrels.
    ranked=[]
    for s in (5,6,7,8):
        for h in (3,4,5,6):
            if h+s>11:continue
            for n in (9,10):
                z=market(v,h,s,n,pace=10,barrel=True)
                if not z:continue
                for equip in (True,False):
                    x=z.copy()
                    if v.lv(MANA,'R')<10:x.go('R')
                    x=buy(x,[MANA,MANA,SWORD] if equip else [MANA]*3)
                    if v.lv(SWORD,'R')<10:x.go(SWORD,'R')
                    if x.failed:continue
                    x.go((92,31),'WWWW')
                    if x.failed:continue
                    while True:
                        y=x.copy().go('SSSSA')
                        if y.failed:break
                        x=y
                        y=x.copy().go('DWWWW')
                        if y.failed:break
                        x=y
                    turns=sum(x.used[(92,y),'C']+2*(x.used[(92,y),'C']>0) for y in range(28,32))
                    score=(turns+8*x.used[MANA,'R']+3*x.used[SWORD,'R']+x.used[SWORD,'E']*(8 if v.lv(SWORD,'E')<13 else 1))/(x.ticks+120)
                    if x.hp>.6:ranked.append((score,x))
    return max(ranked,key=lambda p:p[0])[1] if ranked else r.train(v)

def cart(z,bribes,items):
    q=z.copy().go('R'*bribes,PAWN,'E')
    if q.failed:return
    q=buy(q,items)
    if q.failed:return
    q.go(CITY_ALTAR)
    if not q.failed: return q

def supplies(y,F):
    z=y.copy()
    for p in VILLAGERS[2:]:
        if not z.used[p,'T']:z.go(p,'T')
    if z.failed:return
    gold=z.gold+15*z.loot['hats']
    for n in (0,1,2):
        if not n and z.bank()<1350:continue
        if n>=2 and z.bank()>1900:continue
        needed=n*(12-min(5,z.lv(MANA,'R')//10))+(15 if z.shield<7 else 0)
        items=[MANA]*n
        if not z.sword:
            items+=[SWORD]
            needed+=12-min(5,z.lv(SWORD,'R')//10)
        if z.shield<7:items+=[SHIELD]
        remaining=gold-needed
        if remaining<0:continue
        for heals in range(min(2,remaining//12)+1):
            bribes=[0]
            if F>4 and (remaining-12*heals in (3,4,9,10,16,17)):
                for gap in (5,11,18):
                    if 0<gap-(remaining-12*heals)<=2:bribes.append(gap-(remaining-12*heals))
            for add in bribes:
                q=cart(z,add,items+[LIFE]*heals)
                if q and q.shield>=7:yield q

def improve(z,best):
    f=z.v.lv(CH,'T')
    for u in supplies(z,f):
        # At the altar a point of Heart is worth 30% base speed. Keep the
        # fastest complete bundle per attack, heart, and remaining potion count.
        attempts=[(h,0) for h in (0,2,4,6,8,10,12) if not h or h>u.heart]
        if f>=11:
            attempts+=[(h,s) for s in (5,6,7,8) for h in (0,4) if h>=u.heart and s>u.spirit]
        seen=set()
        for h,s in attempts:
            y=u.copy().stats(s=s,b=99,h=h,order='RET')
            if y.failed:continue
            sig=(y.heart,y.spirit)
            if sig in seen:continue
            seen.add(sig)
            y.go(PRIEST,'T')
            if y.failed:continue
            if y.sword and y.gold>=5 and y.lv(SMITH,'R')>=15:
                while y.gold>=5+y.forge and y.forge<10 and not y.failed:y.go(SMITH,'E')
            if y.failed:continue
            y.go(CH)
            if y.failed:continue
            k=(y.body,y.heart,y.spirit,y.forge,y.health)
            if k not in best or score_budget(y)>score_budget(best[k]):best[k]=y

def score_budget(z):
    return min(z.bank(),2600)+z.hp*160-z.ticks*.8

def pickopts(opts,F):
    best={}
    for z in opts:
        if z.failed or z.bank()<850:continue
        sig=(z.heart,z.spirit,z.used[A,'T'],z.sword)
        if sig not in best or score_budget(z)>score_budget(best[sig]):best[sig]=z
    for z in list(best.values()):
        if z.hp<4:continue
        for n in (2,3):
            z=z.copy().go('T')
            if z.failed or z.bank()<850:break
            best[(z.heart,z.spirit,n,z.sword)]=z
    groups={}
    for z in best.values():
        k=(z.heart,z.used[A,'T'],z.sword)
        value=score_budget(z)
        if k not in groups or value>score_budget(groups[k]):groups[k]=z
    high=list(groups.values())
    chosen=[]
    for fn in (lambda z:z.ticks,lambda z:-score_budget(z),lambda z:-z.hp-z.atk()*1.4-z.gold*.2,lambda z:-z.bank()-z.hp*150):
        for z in sorted(high,key=fn)[:3]:
            if z not in chosen:chosen.append(z)
    return chosen

def evaluate(z):
    trial=z.copy().go('T'*12)
    k=trial.used[CH,'T']
    if not k:return 0,0
    good=z.copy().go('T'*k)
    weight=(k+2)/(good.ticks+95)
    if good.hp<.4:weight*=.95
    return weight,k

def simple(v):
    # Keep solver labels compatible with the in-memory rapid_sim driver.
    opts=[z for z in candidates(v) if not z.failed]
    if not opts:
        z=train(v)
        if z:return z,'Boxes'
        return r.simple(v)
    f=v.lv(CH,'T')
    armored=list(shielded(v)) if f>=7 else []
    if f>=10:
        if v.lv(CH,'R')>=11:
            import sub_castle_gold as gold
            z=finale(v,list(gold.options(v,True)))
            if z:return z,'Stable'
        z=finale(v,[y for y in opts if y.heart==0 and y.spirit>=5]+[y for y in armored if y.heart==0])
        if z:return z,'Stable'
    plans={}
    for z in pickopts(opts,f):improve(z,plans)
    if armored:
        for z in pickopts(armored,f):improve(z,plans)
    ranked=[(*evaluate(z),z) for z in plans.values()]
    if ranked:
        score,n,y=max(ranked,key=lambda t:t[0])
        if f>=11 and max(k for _,k,_ in ranked)>=5:
            from rapid_finish import SteadyJourney,Budget
            from rapid_late import RapidJourney
            chosen=sorted(ranked,key=lambda x:(x[1]>=5,x[1]+.5*x[2].forge+.2*x[2].spirit+min(x[2].bank(),2500)/2200),reverse=True)
            for _,k,u in chosen[:15]:
                if k<5:break
                for cls in (RapidJourney,SteadyJourney):
                    j=cls(v.a,c._report(u))
                    try:j.grow(150,80,22)
                    except Budget:pass
                    if j.b>=120 and j.h>=60:return u,'Stable'
        if n:
            y.go('T'*n)
            if 4<=f<=23 and (v.lv(CH,'R')>=11 or v.lv(CH,'C')<5) and y.heart>=3 and y.bank()>=800:
                q=y.copy().go(ALT)
                if not q.failed:
                    for _ in range(min(4,q.pts)):
                        t=q.copy().go('T')
                        if t.failed:break
                        q=t
                    y=q
            if v.lv(CH,'R')<11 and y.pos==CH and y.heart>=3:
                import sub_castle_gold as gold
                y.__class__=gold.GoldRoute
                for _ in range(5):
                    q=y.copy().go('R')
                    if q.failed or q.mana<100:break
                    y=q
            return y,'Chancellor'
        if v.lv(A,'T')>=8:return y,'Castle'
    return max(opts,key=lambda z:1/(z.ticks+130)),'Assassin'

def finale(v,opts):
    """Look for a stable start among paired kills, extra upgrades and priest routes."""
    from rapid_finish import SteadyJourney,Budget
    from rapid_late import RapidJourney
    raw=[]
    for z in opts:
        if z.heart>2 or z.sword!=.8:continue
        for j in range(4 if z.shield==7 else 2):
            z=z.copy().go('T')
            if z.failed:break
            if z.bank()<850:continue
            x=z.copy().go(VILLAGERS[2],'T',VILLAGERS[3],'T')
            if x.failed:continue
            for gap in (0,1,2,3):
                if x.gold+30+gap<(39 if x.shield==7 else 50):continue
                q=x.copy().go('R'*gap,PAWN,'E')
                if q.failed:break
                for m in (0,1,2):
                    if m==0 and q.bank()<1300:continue
                    a=buy(q.copy(),[MANA]*m+([SHIELD] if q.shield<7 else []))
                    if a.failed:continue
                    for h in (1,2,3,4):
                        if a.gold<12*h:continue
                        y=buy(a.copy(),[LIFE]*h)
                        y.go(CITY_ALTAR).stats(b=99)
                        if y.failed:continue
                        if y.gold>=5:
                            while y.gold>=5+y.forge and not y.failed:y.go(SMITH,'E')
                        y.go(PRIEST,'T')
                        if y.failed:continue
                        for back in (True,False):
                            u=y.copy()
                            if back:u.go(CITY_ALTAR).stats(b=99)
                            u.go(CH)
                            if u.failed:continue
                            n=u.copy().go('T'*7).used[CH,'T']
                            if n>=4:raw.append((n,u))
    seen=set()
    for n,u in sorted(raw,key=lambda e:(-e[0],-e[1].forge,-e[1].spirit,-e[1].bank())):
        key=(u.body,u.heart,u.spirit,u.forge,u.health,n,round(u.hp),int(u.bank()/250))
        if key in seen:continue
        seen.add(key)
        for cls in (RapidJourney,SteadyJourney):
            j=cls(v.a,c._report(u))
            try:j.grow(150,80,22)
            except Budget:pass
            if j.b>=120 and j.h>=60:return u
        if len(seen)>24:break

def shielded(v):
    # Keep nineteen rats for the pawn shop. With two negotiated discounts
    # this pays for a shield before the Assassin and protects repeat kills.
    for h in range(6):
        for s in range(5,12-h):
            z=market(v,h,s,9,barrel=True)
            if not z:continue
            z=buy(z,[MANA,SWORD,SHIELD])
            if z.failed or z.shield<7:continue
            z.go(A,'T')
            if not z.failed:yield z

def train_big(v):
    ready=[]
    for h in (4,5,6):
        for n in (9,10):
            for m in (5,6):
                z=market(v,h,m,n,pace=8,barrel=True)
                if not z:continue
                z.go('E',VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E',CITY_ALTAR)
                if z.failed or z.hp<1:continue
                z.stats(h=99,s=10,order='ER')
                z.go(MANA,'EEE')
                if v.lv(MANA,'R')<10:z.go('RR')
                z=buy(z,[SWORD])
                if v.lv(SWORD,'R')<10:z.go(SWORD,'RR')
                z.go((92,31),'WWWW')
                if z.failed:continue
                while True:
                    y=z.copy().go('SSSSA')
                    if y.failed:break
                    z=y
                    y=z.copy().go('DWWWW')
                    if y.failed:break
                    z=y
                turns=sum(z.used[(92,y),'C']+2*(z.used[(92,y),'C']>0) for y in range(28,32))
                ready.append((turns/(z.ticks+120),z))
    return max(ready,key=lambda p:p[0])[1] if ready else train(v)
