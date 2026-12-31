"""Optional 8-forge opening for the offline ending simulation.
Try the usual approach first, then look for a stronger first trip where
few familiarities have been earned in the castle itself.
"""
from ten_court import (
    Round, VILLAGERS, PAWN, MANA, SHIELD, PRIEST, SEWER, CITY_ALTAR,
    FIREBAT, W, FISH, CH, A, c, m, ceil, dress, ascend, early,
    base, SteadyJourney, Budget, surge
)


def provision(a,first,last):
    z=a.copy().go(VILLAGERS[2],'T'+'R'*first,VILLAGERS[3],'T',PAWN,'E')
    if z.failed or z.gold<27 or z.used[MANA,'E']!=2:return
    z.go(MANA,'E',SHIELD,'E',CITY_ALTAR).stats(s=8,b=99,order='ET')
    z.__class__=Round
    z.go(PRIEST,'T',SEWER,'ETTT',(60,46),'EEE',(53,48),'EEET',(52,48),'EE')
    if z.failed:return
    z.go((67,50))
    if not z.used[(70,50),'T']:z.go((70,50),'TT',(67,50))
    extra=max(0,min(3-z.used[(67,50),'E'],ceil((z.mx-z.mana+120)/455)))
    z.go('E'*extra,(53,56),'TT',(54,53)).stats(b=99)
    z.go((51,52),'T',(48,48),'EEE',(42,54),'TT',(44,54),'E',(43,54),'E',(40,53)).stats(b=99)
    if z.failed:return
    z.go((31,56),'E',(30,54),'T'*10)
    for p in ((31,57),(34,57)):
        z.go(p,'E'*min(3,ceil((z.mx-z.mana+120)/455)))
    z.go((32,47),'T',(28,48),'T',FIREBAT,'T',(40,53)).stats(b=99)
    z.go((57,53),'EEE',W,'T',FISH,'T',(57,60),'EE',(57,59)).stats(b=99)
    z.go((59,68),'EEE',(67,66),'T',(64,58),'T')
    z.go((61,55),'E'*(3-z.used[(61,55),'E']),(69,56),'EE',(70,53),'E'*(2-z.used[(70,53),'E']))
    if z.failed:return
    z.go((79,52),'E',(80,56),'E',(82,56),'T',(86,58),'TT',(91,59),'T',(94,59))
    z.stats(b=99).go((96,57),'T',(96,55),'EE',(97,56),'EE',(94,55),'TEE')
    if z.failed:return
    z.go('T'*max(0,ceil((24+2*z.s['MaxHealth']-z.hp)/2)))
    z.go((89,52),'T',(95,38),'E',(95,37),'E')
    if last:z.go(VILLAGERS[1],'R'*last)
    z.go(PAWN,'E')
    if z.failed or z.gold<100:return
    z.go(MANA,'EE')
    if not z.failed:return dress(z,8,1)


def extra(v):
    if v.skills['ManaKill']<4 or not v.skills['EatThem']:return
    for a in sorted(m.pvp(v,0),key=lambda t:-t.spirit):
        if a.shield<1 or a.hp<3:continue
        donations=max(0,16-a.gold)
        if donations>7:continue
        for first in range(min(donations,4),-1,-1):
            z=provision(a,first,donations-first)
            if not z or z.body<34:continue
            for pace in (4,2,0):
                y=ascend(z,60,True,pace)
                if y.failed or y.body<60:continue
                pre=c._report(y)
                for cls in (base.RapidJourney,SteadyJourney):
                    j=cls(v.a,pre)
                    try:j.grow(225 if cls==base.RapidJourney else 240,380,470)
                    except Budget:continue
                    return y


def simple(v):
    if v.lv((92,31),'C')>=11:
        z=early(v)
        if not z and v.lv(A,'T')>=1 and v.lv(CH,'T')<=2:
            z=extra(v)
        if z:return z,'Stable'
    return surge.simple(v)
