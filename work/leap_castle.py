"""Simulated villager dialogue after combat for a forge upgrade."""
import rapid_castle as rc
from rapid_castle import *
def post(w,f):
    # Include both baseline and post-defeat villager dialogue.
    yield from rc.post(w,f)
    if not w.sword or w.bank()<1000 or w.heart<1:return
    base=w.copy()
    if base.hp<5 and base.gold>=12:base.go(LIFE,'E')
    for p in VILLAGERS[2:]:
        if not base.used[p,'T']:base.go(p,'T')
    if base.failed:return
    # After the villager is down, ask for only the missing coins to reach
    # the next equipment break point before selling the hats.
    missing=(5-(base.gold+30-11-15-12))
    if not 1<=missing<=5 or base.used[VILLAGERS[3],'R']:return
    if base.pos!=VILLAGERS[3]:return
    base.go('R'*missing,PAWN,'E')
    if base.failed:return
    for np in (1,2):
        m=buy(base.copy(),[MANA]*np)
        if m.failed:continue
        if not m.sword:m=buy(m,[SWORD])
        if m.failed:continue
        if m.gold<15 and f>=8:continue
        for nf in (1,):
            u=buy(m.copy(),[SHIELD]+[LIFE]*nf)
            if u.failed:continue
            u.go(CITY_ALTAR)
            if u.failed:continue
            for target,s,back in [(0,0,False),(0,0,True),(3,0,False),(5,0,False),(7,0,False),(9,0,False)]+([(0,7,True),(0,8,False)] if f>=13 else []):
                if target and target<=u.heart:continue
                if s and s<=u.spirit:continue
                z=u.copy().stats(s=s,h=target,b=99,order='ERT')
                z.go(PRIEST,'T')
                if z.failed:continue
                if z.sword and z.gold>=5 and z.lv(SMITH,'R')>=15:
                    while z.gold>=5+z.forge and z.forge<10 and not z.failed:z.go(SMITH,'E')
                if z.failed:continue
                if back:z.go(CITY_ALTAR).stats(b=99)
                z.go(CH)
                if not z.failed:yield z

def simple(v):
    opts,base=rescue(v)
    if not opts:
        z=train(v)
        if z and v.lv((92,31),'C')<26:return z,'Boxes'
        options=[q for q in base if q.arrival]
        if not options:raise ValueError('no approach')
        q=min(options,key=lambda q:q.arrival)
        z=Route(v).go(q.keys[:-1])
        return z,'Fallback'
    al=v.lv(A,'T')
    f=v.lv(CH,'T')
    best=[];practice=[]
    for z in opts:
        for _ in range(3):
            if z.failed:break
            practice.append(z)
            if z.bank()>1150 or z.gold>=12:
                for u in post(z,f):
                    trial=u.copy().go('T'*12)
                    k=trial.used[CH,'T']
                    score=(k+1.9)/(trial.ticks+140)

                    best.append((score,k,u))
            z=z.copy().go('T')
    if best:
        _,k,z=max(best,key=lambda p:(p[1]>0,p[0]))
        if f>=16 and any(q[1]>=5 for q in best):
            from rapid_finish import SteadyJourney,Budget
            from rapid_late import RapidJourney
            candidates=[(n,u) for _,n,u in best if n>=5 and u.shield>=7]
            candidates.sort(key=lambda q:q[0]+min(8,q[1].spirit)+min(3200,q[1].bank())*.002+q[1].heart*.4,reverse=True)
            unique=set()
            fast=None
            for n,u in candidates:
                tag=(u.body,u.spirit,u.heart,u.forge,n,u.health,int(u.bank()/250))
                if tag in unique:continue
                unique.add(tag)
                for mode in (RapidJourney,SteadyJourney):
                    j=mode(v.a,c._report(u))
                    try:j.grow(150,80,22)
                    except Budget:pass
                    if j.b>=120 and j.h>=60 and (fast is None or j.time<fast[0]):
                        fast=(j.time,u)
                if len(unique)>=10 and fast is None and not any(t.forge>=2 and t.spirit>=6 for _,t in candidates):break
            if fast:return fast[1],'Stable'
        if k>=8 or f>=26 and k>=5:return z,'Stable'
        if k:
            z.go('T'*k)
            if 16<=f<=22 and z.heart>=3 and z.bank()>=750:
                y=z.copy().go((54,9))
                if not y.failed:
                    actions='T'*min(y.pts,4)
                    for key in actions:
                        q=y.copy().go(key)
                        if q.failed:break
                        y=q
                    z=y
            return z,'Chancellor'
        if al>=8:return z,'Castle'
    return max(practice,key=lambda q:(q.used[A,'T']+2)/(q.ticks+150)),'Assassin'
