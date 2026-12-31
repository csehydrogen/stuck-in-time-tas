"""Optimized route via the western bat, fisherman and both forest beasts."""
from ten_cycle import *
import ten_box_more as m, ten_box_surge as surge
def long_tour(a,s,loan=0,h=0,extra=1):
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
    z.go((32,47),'T',(28,48),'T',FIREBAT,'T',(40,53)).stats(b=99)
    z.go((57,53),'EEE',(54,53))
    if extra:z.go(W,'T',FISH,'T',(57,60),'EE',(64,58),'T')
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

def capital(v):
    raw=sorted(m.pvp(v,0),key=lambda a:(-a.hp,-a.bank()))
    seen=set()
    for a in raw:
        if a.shield<1 or a.hp<4:continue
        for h in (3,2,1,0):
            for s in (7,8,6,9):
                if a.spirit>s:continue
                for extra in (1,0):
                    x=long_tour(a,s,0,h,extra)
                    if not x:continue
                    for f,l in ((7,1),(8,0),(6,2),(7,0),(6,1),(5,2),(5,1),(4,3)):
                        z=dress(x,f,l)
                        if not z:continue
                        sig=(z.body,z.heart,z.spirit,z.forge,z.health,round(z.hp),round(z.bank()/150))
                        if sig in seen:continue
                        seen.add(sig)
                        yield z
def early(v):
    best=None
    for z in sorted(capital(v),key=lambda z:(-z.heart,-z.atk()-2*z.health,z.ticks)):
        if best and z.heart<best[1]-1:break
        for pace in ((4,2,0) if z.heart<2 else (4,0)):
            q=ascend(z,60,True,pace)
            if q.failed or q.body<60:continue
            pre=c._report(q)
            for cls in (base.RapidJourney,SteadyJourney):
                j=cls(v.a,pre)
                try:j.grow(225 if cls==base.RapidJourney else 240,380,470)
                except Budget:continue
                if not best or j.time<best[0]:best=(j.time,z.heart,q)
                break
            if best:return best[2]
    return None
def simple(v):
    if v.lv((92,31),'C')>=11:
        z=early(v)
        if z:return z,'Stable'
    return surge.simple(v)
if __name__=='__main__':
    import sys,ten_run
    ten_run.setup(**ten_run.DEFAULTS)
    v=fc.view(sim.load_checkpoint(int(sys.argv[2]),sys.argv[1]))
    for i in range(12):
        z,k=simple(v)
        print(i,k,stat(z),flush=True)
        if k=='Stable':
            import rapid_finish
            p=c._report(z)
            p['_purchased_life']=z.used[LIFE,'E']
            print(rapid_finish.choose(v.a,p,True)['seconds'])
            break
        sim.city_xp(v.a,v.rows,z,20,True)
        v=fc.view(v.a)
