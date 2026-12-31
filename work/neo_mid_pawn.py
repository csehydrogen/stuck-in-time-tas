from neo_mid_trade import *
def front(v):
    stock=north(v)+fc.prefixes(v)
    for q in stock:
        if q.heart<3:continue
        for s in (3,4,5):
            y=q.copy().stats(b=99,s=s,order='ET')
            for sword in (0,1):
                z=y.copy()
                if sword:z.go((71,44),'E')
                z.go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
                if z.failed:continue
                for old in (True,False):
                    x=z.copy()
                    if old:x.go('T')
                    if x.failed:continue
                    if x.hp<21:
                        x.go(FLY,'TE')
                        x.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-x.hp)/2)))
                    else:x.go(FLY,'EE')
                    x.go(MINE,'E')
                    if x.failed:continue
                    for first in (True,False):
                        y2=x.copy()
                        if first:y2.go(PRIEST,'T')
                        y2.go(VILLAGERS[0],'T',CITY_ALTAR)
                        if not y2.failed and y2.hp>.1:yield y2
def market(v):
    opts=better(front(v),lambda z:((z.heart,z.body,z.spirit,z.gold,z.used[PRIEST,'T'],z.sword),z.hp*68+z.bank()-z.ticks*.47,z))
    for r in opts:
        for b in (99,r.body):
            q=r.copy().stats(b=b,h=99,order='TR')
            for j in range(1,5):
                if j>1:q.go(VILLAGERS[j-1],'T')
                if q.failed:break
                if j<2:continue
                a=q.copy().go(PAWN,'E',CITY_ALTAR)
                if a.failed:continue
                for s in (6,8,10,11,13):
                    z=a.copy().stats(s=s,h=99,order='ER')
                    if z.spirit<s-1:continue
                    c._shops(z,[MANA]*5)
                    if z.failed:continue
                    if not z.used[PRIEST,'T'] and z.hp>8:z.go(PRIEST,'T')
                    if not z.failed:yield z
def traded(v,pt,target,key='R'):
    left=max(1,ceil((7.5*target*(target+19)-v.xp(pt,key))/20))
    xs=better(market(v),lambda z:((z.heart,z.spirit),z.mana+z.pots*650+z.big*z.mx*.895-z.ticks*.38,z))
    return c.best([c.advance(z,pt,key,left) for z in xs],pt,key)
