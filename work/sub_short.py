"""Castle approach via the first hat only, with early merchant training."""
import sub_castle_runway as u
from sub_castle_runway import (Route, c, fc, A, CH, ALTAR, MINE, VILLAGERS, PAWN,CITY_ALTAR, MANA, SHIELD, SWORD, LIFE, buy,sim)
from math import ceil
def one(v,h,s,barrel=True):
    z=u.intro(v,h,s,9)
    if not z:return
    z.stats(b=99)
    if barrel:z.go((66,46),'E')
    z.go(MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
    z.stats(b=99).go(PAWN,'E',MANA)
    if z.failed:return
    z=buy(z,[MANA,SWORD])
    if not z.sword:return
    return z.go(A,'T')
def first(v):
    if v.lv(MANA,'R')<10 or v.lv(SWORD,'R')<10:return []
    return [z for h in (0,1,2,3,4,5,6,7) for s in range(4,10-h) if (z:=one(v,h,s)) and not z.failed]
def train(v):
    rank=[]
    for h in (3,4,5,6):
        for s in range(5,12-h+1):
            for n in (9,10):
                z=u.market(v,h,s,n,pace=11,barrel=True)
                if not z:continue
                for bargain in (1,3):
                    x=z.copy()
                    if v.lv(MANA,'R')<10:x.go('R'*bargain)
                    x=buy(x,[MANA,MANA,SWORD])
                    if not x.sword:continue
                    if v.lv(SWORD,'R')<10:x.go(SWORD,'R'*bargain)
                    x.go((92,31),'WWWW')
                    if x.failed:continue
                    while True:
                        y=x.copy().go('SSSSA')
                        if y.failed:break
                        x=y
                        y=x.copy().go('DWWWW')
                        if y.failed:break
                        x=y
                    turns=sum(x.used[(92,m),'C']+2 for m in range(28,32))
                    score=(turns+3*x.used[MANA,'R']+3*x.used[SWORD,'R']+6)/(x.ticks+120)
                    if x.hp>.6:rank.append((score,x))
    return max(rank,key=lambda p:p[0])[1] if rank else u.train(v)
def simple(v):
    if v.lv(A,'T')>=7:return u.simple(v)
    if v.lv(MANA,'R')>=10 and v.lv(SWORD,'R')>=10:
        options=first(v)
        if options:
            if any(not z.failed for z in u.candidates(v)):return u.simple(v)
            return min(options,key=lambda z:z.ticks),'Assassin'
    z=train(v)
    if z:return z,'Boxes'
    return u.simple(v)
