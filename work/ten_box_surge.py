"""Royal approach via the north-east beast. Synthetic simulation only."""
from ten_royal import *
import ten_box_more as m

def long_tour(a,s,loan=1):
    z=a.copy().go(VILLAGERS[2],'T',VILLAGERS[3],'T'+'R'*loan,PAWN,'E')
    z.go(CITY_ALTAR).stats(s=s,b=99,order='ET')
    z.go(PRIEST,'T',SEWER,'E','TTT',(60,46),'EEE',(53,48),'EEET',(52,48),'EE')
    if z.failed:return
    z.go((67,50))
    if not z.used[(70,50),'T']:
        z.go((70,50),'TT',(67,50))
    ether=max(0,min(3-z.used[(67,50),'E'],ceil((z.mx-z.mana+120)/455)))
    z.go('E'*ether,(53,56),'TT',(54,53)).stats(b=99)
    z.go((51,52),'T',(48,48),'EEE',(42,54),'TT',(44,54),'E',(43,54),'E',(40,53)).stats(b=99)
    if z.failed:return
    z.go((31,56),'E',(30,54),'T'*10)
    for p in ((31,57),(34,57)):
        z.go(p,'E'*min(3,ceil((z.mx-z.mana+120)/455)))
    z.go((32,47),'T',(28,48),'T',(40,53)).stats(b=99)
    z.go((57,53),'EEE',(54,53))
    z.go((61,55),'E'*(3-z.used[(61,55),'E']),(69,56),'E'*(2-z.used[(69,56),'E']),(70,53),'E'*(2-z.used[(70,53),'E']))
    if z.failed:return
    z.go((79,52),'E',(80,56),'E',(82,56),'T',(86,58),'TT',(91,59),'T',(94,59))
    z.stats(b=99).go((96,57),'T',(96,55),'EE',(97,56),'EE',(94,55),'TEE')
    if z.failed:return
    z.go('T'*max(0,ceil((24+2*z.s['MaxHealth']-z.hp)/2)))
    z.go((89,52),'T',(95,38),'E',(95,37),'E',MANA)
    if z.failed or z.gold<12:return
    z.go('E',PAWN,'E')
    if z.failed or z.gold<40:return
    z.go(MANA,'EE',SHIELD,'E')
    if not z.failed:return z

def dress(z,forge,heals):
    gold=sum(range(5,5+forge))+12*heals
    if z.gold<gold:return
    a=z.copy()
    if heals:a.go(LIFE,'E'*heals)
    a.go(CITY_ALTAR).stats(b=99)
    a.go(SMITH,'E'*forge,CH)
    if not a.failed and a.mana>=340:return a

def early(v):
    seen=set()
    trials=[]
    for a in m.pvp(v,0):
        if a.shield<1 or a.hp<5:continue
        for s in (7,8,9):
            if a.spirit>s:continue
            for loan in (1,0):
                x=long_tour(a,s,loan)
                if not x:continue
                for f,h in ((6,1),(7,0),(6,0),(5,1),(5,0)):
                    z=dress(x,f,h)
                    if not z:continue
                    key=(z.body,z.spirit,z.forge,z.health,round(z.hp),int(z.mana/40))
                    if key in seen:continue
                    seen.add(key)
                    trials.append(z)
    for z in sorted(trials,key=lambda z:(-z.atk()-2*z.health,z.ticks)):
        for pace in (3,2,0):
            q=ascend(z,60,True,pace)
            if q.failed or q.body<60:continue
            pre=c._report(q)
            for cls in (base.RapidJourney,SteadyJourney):
                j=cls(v.a,pre)
                try:j.grow(225 if cls==base.RapidJourney else 240,380,470)
                except Budget:continue
                return q

def simple(v,**opts):
    if v.xp(CH,'T') or v.lv(A,'T')>=2:
        z=early(v)
        if z:return z,'Stable'
    if v.lv(CH,'T')>=3:return fast(v)
    return m.reach(v,**opts)

def demo(seed=124,start=797,label='tb0',**opts):
    return m.run(lambda v:simple(v,**opts),seed,start,label,'finish',1)
