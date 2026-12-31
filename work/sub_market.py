"""Fast bulk trading, village training, and 1x mana budgeting for simulated city."""
import sub_city as sc
from sub_city import *
from math import ceil
def north(v):
    if hasattr(v,'north'):return v.north
    feats=[]
    for h in range(8,-1,-1):
        for m in (3,4):
            z=ca.Route(v).go('WD'+'T'*10+'AASS')
            z.stats(b=99,s=m,h=h,order='RET')
            z.go('DSTSS')
            if z.failed:continue
            if z.mana<330:z.go('E')
            z.go('DDDDWWESSDDDDS')
            if z.failed:continue
            if z.mana<230:z.go('E')
            z.go('WDDD'+'T'*10+'AA')
            if z.failed:continue
            z.stats(b=99)
            if z.mana<380:z.go('WWEESS')
            z.go('AAAWWWTTWW')
            if z.failed:continue
            z.go('E')
            z.go('DDDTTAAAEEWWWW')
            if z.failed:continue
            assert z.pos==ALTAR
            feats.append(fc._fast(z))
    v.north=feats
    return feats

def rich(v,prefer=False):
    if hasattr(v,'rich'):return v.rich
    opts=[]
    for q in north(v)+fc.prefixes(v):
        if q.heart<2 or q.hp<.5:continue
        for s in (4,6,8):
            r=q.copy().stats(b=99,s=s,order='ET').go((66,46),'E')
            if r.failed:continue
            if v.skills['ManaKill']>=2:
                plain=r.copy().go(MINE,'E')
                if not plain.failed:opts.append(plain)
            r.go(MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
            if r.failed:continue
            for old in (True,False):
                z=r.copy()
                if old:z.go('T')
                if z.failed:continue
                k=z.copy().go(FLY,'EE',MINE,'E')
                if not k.failed and k.hp>2:opts.append(k)
                if z.hp<21:
                    k=z.go(FLY,'TE')
                    if k.failed:continue
                    for count in (1,ceil((24+2*v.skills['MaxHealth']-k.hp)/2)):
                        a=k.copy().go('T'*count,MINE,'E')
                        if not a.failed:opts.append(a)
    v.rich=opts
    return opts

def better(items,fun):
    r={}
    for k,score,z in map(fun,items):
        if k not in r or r[k][0]<score:r[k]=(score,z)
    return [v[1] for v in r.values()]
def town(v):
    if hasattr(v,'city'):return v.city
    bases=better(rich(v),lambda z:((z.heart,z.body,z.gold,z.spirit),z.hp*58+z.bank()-z.ticks*.75,z))
    passed=[]
    for q in bases:
        r=q.copy().go(VILLAGERS[0],'T',CITY_ALTAR)
        if r.failed:continue
        for high in (False,True):
            z=r.copy().stats(h=99) if high else r.copy().stats(b=99)
            if z.failed:continue
            for mode in (0,1):
                u=z.copy()
                if u.gold<12 and not mode:u.go(PAWN,'E')
                u.go(VILLAGERS[1],'T')
                if u.failed:continue
                if mode and u.gold<12:u.go(PAWN,'E')
                u.go(MANA,'E',VILLAGERS[2],'T',VILLAGERS[3],'T')
                if u.failed or u.hp<.7:continue
                passed.append(u)
                if z.gold>=12:break
    v.city=better(passed,lambda z:((z.heart,z.gold,z.spirit,z.loot['hats']),z.hp*35+min(z.bank(),4500)-z.ticks,z))
    return v.city

def speak(v,pt,target,key='R'):
    left=max(1,ceil((7.5*target*(target+19)-v.xp(pt,key))/20))
    opts=[]
    for q in north(v)+fc.prefixes(v):
        if q.heart<2 or q.hp<.6:continue
        for s in (4,6,8):
            r=q.copy().stats(s=s,h=99,order='RE' if s==4 else 'ER')
            r.go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE',FLY,'EE',MINE,'E')
            if not r.failed:opts.append(r)
    if v.skills['ManaKill']>=2:
        fav=sorted(town(v),key=lambda z:-z.heart-.7*z.loot['hats']-.00018*z.bank())
        for q in fav[:10]:
            r=q.copy().go(PAWN,'E',CITY_ALTAR)
            if r.failed:continue
            for s in (4,8,10,12):
                z=r.copy().stats(s=s,h=99,order='ER')
                c._shops(z,[MANA]*5)
                if not z.failed:opts.append(z)
    opts=better(opts,lambda z:((z.pos,z.heart,z.spirit),min(z.mana+z.pots*650+z.big*z.mx*.89,left*200)-z.ticks*.52,z))
    res=[c.advance(q,pt,key,left) for q in opts]
    if not res:return fc._speak(v,pt,target,key)
    return c.best(res,pt,key)

def burns(v):
    poss=[]
    for z in town(v):
        n=z.loot['hats']
        if n<2:continue
        q=z.copy().go(CITY_ALTAR).stats(h=99)
        for priest in (True,False):
            y=q.copy()
            if priest:y.go(PRIEST,'T')
            if y.failed or y.hp<.75:continue
            y.go(SEWER,'E')
            if y.pos!=MINE:continue
            y.go(BONFIRE,'E'*n)
            if not y.failed:poss.append(y)
    return min(poss,key=lambda r:(r.ticks+120-500*r.used[PRIEST,'T'])/r.burned['VillagerAffinity'],default=None)
def sam(v,goal):
    xp=v.a['SkillsData']['Skills']['DefenseEfficiency']['Xp']
    speak=v.lv(SAMURAI,'R')<12
    n=ceil((2790-v.xp(SAMURAI,'R'))/20) if speak else ceil((f.skillxp(goal)-f.skillxp(v.skills['DefenseEfficiency'])-xp)/50)
    k='R' if speak else 'E';opts=[]
    for z in sorted(town(v),key=lambda z:-z.heart-z.loot['hats']-.0003*z.bank())[:14]:
        r=z.copy().go(PAWN,'E',CITY_ALTAR)
        if r.failed:continue
        for sp in (8,11):
            a=r.copy().stats(s=sp,h=99,order='ER')
            for count in (2,3,4):
                y=c._shops(a.copy(),[MANA]*count)
                y.go(SEWER,'E')
                if y.failed or y.pos!=MINE:continue
                y.go((57,60),'EE',(59,68),'EEE',SAMURAI)
                if y.failed:continue
                x=c.advance(y,SAMURAI,k,min(n,90 if speak else y.gold))
                if x.used[SAMURAI,k]:opts.append(x)
    return c.best(opts,SAMURAI,k)
class Policy(sc.Policy):
    def __init__(self,hp=1,delay=3,prep=0,upgrade=99,**kw):
        super().__init__(**kw)
        self.hp=hp
        self.delay=delay;self.prep=prep;self.upgrade=upgrade
    def play(self,v,villager=12,early=True):
        s=v.skills
        if v.lv(SEWER,'E')<10 or s['GhostVision']:return super().play(v,villager,early)
        mk=s['ManaKill']
        if mk<1:return speak(v,CAPORAL,10),'Caporal'
        if v.lv(SMITH,'R')<10:return speak(v,SMITH,10),'Forge'
        if mk<min(self.mk,self.delay):return speak(v,CAPORAL,[10,21,31,41,52][mk]),('Caporal' if mk<2 else 'Mana3')
        if s['MaxHealth']<self.hp:return speak(v,PRIEST,[7,17,28][s['MaxHealth']]),'Priest'
        if v.lv(SEWER,'E')<20:return speak(v,SEWER,20,'E'),'Return sewer'
        if s['VillagerAffinity']>=self.upgrade and mk<self.mk:
            return speak(v,CAPORAL,[10,21,31,41,52][mk]),'Mana3'
        if s['VillagerAffinity']>=abs(self.prep)%10 and self.prep and s['DefenseEfficiency']<self.prep//10:
            y=sam(v,self.prep//10)
            if y:return y,'Samurai'
        if s['VillagerAffinity']<villager:
            y=burns(v)
            if y:return y,'Town'
            if mk<min(self.mk,3):return speak(v,CAPORAL,[10,21,31,41,52][mk]),'Mana3'
        if s['DefenseEfficiency']<self.defense and s['VillagerAffinity']>=villager:
            y=sam(v,self.defense)
            if y:return y,'Samurai'
        if v.lv(SMITH,'R')<15:return speak(v,SMITH,15),'Forge'
        if mk<self.mk:return speak(v,CAPORAL,[10,21,31,41,52][mk]),'Mana3'
        return super().play(v,villager,early)
