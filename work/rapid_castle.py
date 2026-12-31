"""In-memory route search for phases 21-25, including ManaKill on the way to town."""
import tas_city as c,fast_city as fc,fast_castle as old, tas_chain_test as sim
from tas_city import (SEWER,MINE,VILLAGERS,PAWN,CITY_ALTAR,PRIEST,SWORD,SHIELD,
                      MANA,LIFE,SMITH,CHANCELLOR as CH,ASSASSIN as A,ALTAR)
from math import ceil
from collections import Counter
from time import perf_counter

class Route(c.Run):
    def copy(self):
        r=super().copy()
        r.__class__=Route
        return r
    def step(self,key):
        e=c.tr.elements[self.pos]
        super().step(key)
        if self.failed:return
        if key=='T' and e=='EnemyLvl1':
            self.loot['rats']+=1
            if self.loot['rats']==20 and self.s['RodentCape']:
                self.loot['rats']=0
                self.shield=self.s['RodentCape']
        if key=='E' and e=='WoodPile':self.sword=.2

def buy(r,order):
    for item in order:
        price=c.SHOP[item]-min(5,r.lv(item,'R')//10)
        if r.failed:return r
        if r.gold>=price and r.used[item,'E']<(5 if item in (MANA,LIFE) else 1):
            r.go(item,'E')
    return r

def intro(v,h,m,n,wood=False):
    z=Route(v).go('WD'+'T'*10+'AASS')
    z.stats(b=99,s=m,h=h,order='ERT').go('DSTSS')
    if z.failed or z.spirit!=m or z.heart!=h:return z
    if z.mana<250:z.go('E')
    z.go('DDDDWWESSDDDDS' if wood else 'DDDDDDDDS')
    if z.mana<145:z.go('E')
    if z.failed:return z
    z.go('WDDD'+'T'*n+'AA')
    z.stats(b=99).go('WW')
    if z.mana<335:z.go('E')
    if z.mana<250:z.go('E')
    z.go('SSAAAWWWTTWWDDDTTAAA')
    if not z.failed:
        z.go('E'*min(3,max(0,ceil((z.mx-125-z.mana)/445))))
        z.go('WWWW')
        if not z.failed:assert z.pos==ALTAR
    return z

def routes(v,train=False):
    for m in ([5,6,7,8] if train else [4,5,6,7,3]):
        for h in ([4,3,2] if train else [0,1,2,3,4,5,6]):
            for n in ([9] if train else [9,10]):
                z=intro(v,h,m,n)
                if z.failed or z.heart!=h or z.pos!=ALTAR:continue
                if not train and h==0 and n==10:
                    yield z.copy().stats(b=99).go(MINE,'E')
                for high in ([9,11] if train else [h]):
                    y=z.copy().stats(b=99,h=high,order='RT')
                    y.go((66,46),'E',MINE,'E')
                    if y.failed:continue
                    assert y.pos==SEWER
                    yield y

def before(v,train=False):
    for z in routes(v,train):
        if z.failed:continue
        z.go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=99)
        z.go(VILLAGERS[1],'T',PAWN,'E',MANA)
        if z.failed:continue
        if train:
            z=buy(z,[MANA]*3)
            if not z.failed:yield z.go(A)
        else:
            for cart in ([MANA,MANA,SWORD],[MANA,SWORD],[MANA,MANA]):
                if z.gold<sum(c.SHOP[t]-min(5,v.lv(t,"R")//10) for t in cart):continue
                g=buy(z.copy(),cart)
                g.go(A,'T')
                yield g

def debug(n,label='final124'):
    a=sim.load_checkpoint(n,label);v=fc.view(a)
    print('loop',n,'A/CH',v.lv(A,'T'),v.lv(CH,'T'),'skills',v.skills['BodyControl'],v.skills['DefenseEfficiency'])
    def pr(z):
        print(z.pos,z.failed,'B/S/H',z.body,z.spirit,z.heart,'weapon',z.sword,z.shield,'pots',z.big,z.pots,'g',z.gold,'hp',round(z.hp,2),'m',round(z.bank()),'spent',round(z.spent),'arr',z.arrival,'sec',round(z.ticks/60,2))
    p=list(before(v));t=list(before(v,True))
    print('paths',len(p),len(t),len([z for z in p if not z.failed]),len([z for z in t if not z.failed]))
    for z in sorted(p,key=lambda x:x.arrival or 1e5)[:3]:pr(z)
    for z in sorted((z for z in p if not z.failed),key=lambda x:-x.bank())[:2]:pr(z)
    for z in sorted(t,key=lambda x:-x.bank())[:2]:pr(z)
    if t:print(t[0].keys)


def train(v):
    opts=[]
    for z in routes(v,True):
        if z.failed:continue
        z.go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=99)
        z.go(VILLAGERS[1],'T',PAWN,'E',MANA)
        if z.failed:continue
        deal=z.copy()
        if v.lv(MANA,'R')<10:deal.go('R')
        deal=buy(deal,[MANA,MANA,SWORD])
        if not deal.failed and v.lv(SWORD,'R')<10:deal.go('R')
        if not deal.failed:opts.append(deal)
        if v.lv(MANA,'R')>=10 or deal.failed:opts.append(buy(z.copy(),[MANA,MANA,SWORD]))
        opts.append(buy(z.copy(),[MANA]*4).go(SWORD))
        for n in (1,2):
            r=z.copy().go('E',VILLAGERS[2],'T')
            if n==2:r.go(VILLAGERS[3],'T')
            if r.failed:continue
            r.go(PAWN,'E',CITY_ALTAR).stats(h=99,s=9,order='ER')
            r=buy(r,[MANA]*4)
            if not r.failed:opts.append(r)
    ranked=[]
    seen=set()
    for z in opts:
        if z.failed or z.keys in seen:continue
        seen.add(z.keys)
        z.go(A)
        if z.failed:continue
        for _ in range(10):
            w=z.copy().go('ASSSSSS')
            if w.failed:break
            z=w
            w=z.copy().go('WWWWWWD')
            if w.failed:break
            z=w
            assert z.pos==A
        turns=sum(z.used[(92,y),'C']+2*(z.used[(92,y),'C']>0) for y in range(28,33))
        if turns:
            rank=(turns+15+12*z.used[MANA,'R']+3*z.used[SWORD,'R']+z.used[SWORD,'E']*(14 if v.lv(SWORD,'E')<13 else 2))/(z.ticks+180)
            ranked.append((rank,z))
    return max(ranked,key=lambda p:p[0])[1] if ranked else None

def prune(opts):
    # Retain fast and high-budget representatives of different cart options.
    opts=sorted(opts,key=lambda y:y.ticks)
    rules=[lambda q:-q.ticks,lambda q:q.atk()*320+q.hp*120+q.bank(),
           lambda q:q.bank()+q.hp*80-.38*q.ticks,
           lambda q:q.hp+q.gold*.52+q.shield*2+.004*min(q.bank(),3500)+q.sword*10,
           lambda q:q.hp*.8+q.atk()+.002*min(q.bank(),3600)-q.ticks*.005,
           lambda q:q.bank()-.62*q.ticks+q.hp*160+q.sword*350]
    ans=[]
    for metric in rules:
        for q in sorted(opts,key=metric,reverse=True)[:2]:
            if q not in ans:ans.append(q)
    return ans

def rescue(v):
    base=list(before(v))
    good=[z for z in base if not z.failed]
    return prune(good),base

def post(w,f):
    # Sell two extra hats. Level at the altar before buying healing if possible.
    base=w.copy()
    if base.hp<5 and base.gold>=12:base.go(LIFE,'E')
    for p in VILLAGERS[2:]:
        if not base.used[p,'T']:base.go(p,'T')
    if base.failed:return
    base.go(PAWN,'E')
    if base.failed:return
    for np in ([0,1,2] if base.bank()>1700 else [1,2]):
        m=buy(base.copy(),[MANA]*np)
        if m.failed:continue
        if not m.sword:m=buy(m,[SWORD])
        if m.failed:continue
        if m.gold<15 and f>=8:continue
        for nf in ([0,1,2] if m.gold>=26 else [0,1]):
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

def demo(start=841,label='final124',limit=250,mode=simple):
    a=sim.load_checkpoint(start,label)
    sec=0;prev='';at=perf_counter()
    for i in range(limit):
        v=fc.view(a);z,action=mode(v)
        if i%10==0 or action!=prev:
            print(i,round(sec),action,'B/S/H',z.body,z.spirit,z.heart,'g',z.gold,'hp',round(z.hp,1),'mana',round(z.bank()),'def',z.shield,'f',z.forge,'A',v.lv(A,'T'),'CH',v.lv(CH,'T'),'kills',z.used[CH,'T'],'boxes',v.lv((92,31),'C'),round(perf_counter()-at,1),flush=True)
        if z.failed:raise ValueError((z.pos,z.failed))
        prev=action
        if action=='Stable':break
        sim.city_xp(a,v.rows,z,20,True)
        sec+=z.ticks/60
if __name__=='__main__':demo()
