"""Experimental castle alternate: collect gold from a discovered stash en route."""
import sub_castle as b
from sub_castle import (Route, c, fc, A, CH, ALTAR, MINE, VILLAGERS, PAWN,
                        CITY_ALTAR, MANA, SHIELD, SWORD, LIFE, buy)
from math import ceil
STASH=(67,55)

class GoldRoute(Route):
    def copy(self):
        z=super().copy()
        z.__class__=GoldRoute
        return z
    def step(self,key):
        p=self.pos
        is_gold=key=='E' and p==STASH
        if not is_gold and not (key=='R' and p==CH):
            return super().step(key)
        k=p,key
        n=self.used[k]
        if is_gold and (n or self.v.lv(CH,'R')<11):raise ValueError('stash unavailable')
        lv=self.lv(p,key)
        cost=(250 if is_gold else 300/(1+.1*self.s['DirtyJokes']))/(1+lv/20)**.8
        speed=1+.3*self.heart
        self.keys+=key
        ticks=ceil(cost/speed)
        while (self.pots or self.big) and ticks>1 and self.mana-(ticks-1)*speed<=self.mx*.1:self.drink()
        self.ticks+=ticks
        if self.mana<=cost:self.failed='mana';return
        self.spent+=cost
        self.timer=0
        self.mana-=cost
        self.x[k]+=14*(1 if n else 3)/(1+lv//10/3 if key=='R' else 1)
        self.used[k]+=1
        if is_gold:self.gold+=10
        if self.mana<=self.mx*.1:self.drink()

def save_gold(v,h,s,n,loan=0):
    z=GoldRoute(v).go('WD'+'T'*10+'AASS')
    z.stats(b=99,s=s,h=h,order='ERT').go('DSTSS')
    if z.failed or z.spirit<s or z.heart<h:return
    if z.mana<250:z.go('E')
    z.go('DDDDDDDDS')
    if z.mana<145:z.go('E')
    z.go('WDDD'+'T'*n+'AA')
    z.stats(b=99)
    if z.mana<530:z.go('WWEESS')
    z.go('AAAEWWWTTWWDDDTTAAA')
    if z.failed:return
    z.go('E'*min(3,max(0,ceil((z.mx-125-z.mana)/445))))
    z.go('WWWW').stats(b=99)
    z.go((66,46),'E',MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
    z.stats(b=99).go(VILLAGERS[1],'T','R'*loan,PAWN,'E',MANA)
    if not z.failed:return z

def options(v,low=False):
    for n in (10,9):
        for h in ((0,) if low else (0,1,3,5,7)):
            for s in ((5,6,7,8,9) if low else (3,4,5,6,7)):
                if s+h>11:continue
                for loan in ((0,1) if n==9 and low else (0,)):
                    z=save_gold(v,h,s,n,loan)
                    if not z:continue
                    for items in ([MANA,SWORD,SHIELD],[MANA,MANA,SWORD,SHIELD],[MANA,MANA,SWORD]):
                        if z.gold<sum(c.SHOP[t]-min(5,v.lv(t,'R')//10) for t in items):continue
                        y=buy(z.copy(),items)
                        if not y.failed:
                            y.go(A,'T')
                            if not y.failed:yield y

def simple(v):
    f=v.lv(CH,'T')
    if v.lv(CH,'R')>=11 and f>=8:
        if f>=12:
            q=b.finale(v,list(options(v,True)))
            if q:return q,'Stable'
        plans={}
        for z in b.pickopts(list(options(v)),f):b.improve(z,plans)
        if plans:
            score,k,y=max([(*b.evaluate(z),z) for z in plans.values()],key=lambda t:t[0])
            if k:
                y.go('T'*k)
                return y,'Chancellor'
    z,kind=b.simple(v)
    if kind=='Chancellor' and z.pos==CH and v.lv(CH,'R')<11:
        z.__class__=GoldRoute
        n=min(10,max(1,ceil((2475-v.xp(CH,'R'))/20)))
        for _ in range(n):
            q=z.copy().go('R')
            if q.failed or q.mana<60:break
            z=q
    return z,kind
