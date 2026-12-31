"""Optimized route via the western bat, fisherman and both forest beasts."""
from ten_cycle import *
import ten_box_more as m, ten_box_surge as surge
def long_tour(a,s,loan=0,h=0,extra=1,boost=0,sam=0):
    z=a.copy().go(VILLAGERS[2],'T',VILLAGERS[3],'T'+'R'*loan,PAWN,'E')
    z.__class__=Round
    z.go(CITY_ALTAR).stats(s=s,h=h,b=99,order='ERT')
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
    if boost:
        if boost>=2:z.go((20,53),'T',(19,55),'TT',(18,51),'T')
        z.go((26,50),'T',(24,47),'TT')
    z.go((32,47),'T',(28,48),'T',FIREBAT,'T',(40,53)).stats(b=99)
    z.go((57,53),'EEE',(54,53))
    if extra:z.go(W,'T',FISH,'T',(57,60),'EE',(64,58),'T')
    if sam:z.go((57,59)).stats(b=99).go((59,68),'EEE',(67,66),'T')
    z.go((61,55),'E'*(3-z.used[(61,55),'E']),(69,56),'EE',(70,53),'E'*(2-z.used[(70,53),'E']))
    if z.failed:return
    z.go((79,52),'E',(80,56),'E',(82,56),'T',(86,58),'TT',(91,59),'T',(94,59))
    z.stats(b=99).go((96,57),'T',(96,55),'EE',(97,56),'EE',(94,55),'TEE')
    if z.failed:return
    z.go('T'*max(0,ceil((24+2*z.s['MaxHealth']-z.hp)/2)))
    z.go((89,52),'T',(95,38),'E',(95,37),'E',MANA)
    if z.failed or z.gold<12 or z.used[MANA,'E']>2:return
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


from neo_skip import Agile,trial,prefix
import neo_skip
def equip(v,hmin=2):
    raw=sorted(m.pvp(v,0),key=lambda a:(-a.hp,-a.bank()))
    seen=set()
    for a in raw:
        if a.shield<1 or a.hp<3:continue
        for h in range(7,hmin-1,-1):
            for s in (6,7,8,9,5):
                if a.spirit>s:continue
                for boost in (1,2,0):
                    for sam in (0,1):
                        x=long_tour(a,s,0,h,1,boost,sam)
                        if not x:continue
                        for f,l in ((8,2),(7,3),(7,2),(8,1),(7,1),(8,0),(6,2),(7,0),(6,1),(5,2),(5,1),(4,3)):
                            z=dress(x,f,l)
                            if not z:continue
                            sig=(z.body,z.heart,z.spirit,z.forge,z.health,round(z.hp),round(z.bank()/150))
                            if sig in seen:continue
                            seen.add(sig)
                            yield z,(h,s,boost,sam,f,l)
def run(v,hmin=2):
    raw=list(equip(v,hmin))
    print('equipment',len(raw),[(h,len([1 for z,i in raw if z.heart==h]))for h in range(2,8)],flush=True)
    p=[]
    for z,info in sorted(raw,key=lambda e:e[0].ticks):
        for pace in (8,6,4,0):
            q=ascend(z,60,True,pace)
            if q.failed or q.body<60:continue
            p.append((q,info+(pace,)))
            if pace<=q.heart and z.heart>=pace:break
    print('passes',len(p),flush=True)
    best=None
    for q,info in sorted(p,key=lambda e:e[0].ticks):
        if best and q.ticks/60>best[0].ticks/60+40:break
        a=c._report(q)
        a['_purchased_life']=q.used[LIFE,'E']
        for cls in (Agile,SteadyJourney):
            j=cls(v.a,a)
            try:j.grow(240,380,470)
            except Budget:continue
            print(info,stat(q),q.ticks/60,j.time,flush=True)
            if not best or j.time<best[1]:best=(q,j.time)
            break
    return best
if __name__=='__main__':
    import sys
    a,p=prefix(sys.argv[1],int(sys.argv[2]))
    Agile.opening=8;Agile.cap=15
    run(fc.view(a),int(sys.argv[3]))
