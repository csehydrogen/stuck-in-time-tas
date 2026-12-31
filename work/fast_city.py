"""Offline speed experiments for password to GhostVision, using tas_city combat."""
from math import ceil
from collections import Counter
import tas_city as c
from tas_city import (SEWER, MINE, CAPORAL, SMITH, PRIEST, NECRO, BONFIRE,
                      ALTAR,CITY_ALTAR,PAWN,MANA,LIFE,SWORD,SHIELD,BOOTS,
                      VILLAGERS,EAST,SAMURAI)
import tas_forest as f
BAT=(86,65)
WOLF=(91,59)
BEAST=(89,52)
ELDER=(53,48)
FLY=(60,46)
_paths={}
def view(a):
    v=c.parse(a)
    v.paths=_paths
    return v

class Fast(c.Run):
    def copy(self):
        z=super().copy()
        z.__class__=Fast
        return z
    def step(self,key):
        p=self.pos
        if key=='R' and p==ELDER:
            speed=1+.3*self.heart
            cost=200/(1+self.lv(p,'R')/20)**.8/(1+.1*self.s['DirtyJokes'])
            self.keys+=key
            self.ticks+=ceil(cost/speed)
            while (self.pots or self.big) and self.mana-cost<=.1*self.mx:self.drink()
            if self.mana<=cost:self.failed='mana';return
            self.spent+=cost
            self.mana-=cost
            self.timer=0
            self.x[p,key]+=14*(1 if self.used[p,key] else 3)/(1+self.lv(p,key)//10/3)
            self.used[p,key]+=1
            return
        if key=='T' and p in (BAT,(79,68),f.FISH):
            enemy=c.tr.elements[p]
            bat=enemy=='FireBat'
            prev=c.MOBS.get(enemy)
            c.MOBS[enemy]=(3000,2000,2,50,'',1) if bat else (6000,5000,3,50,'',1)
            try:super().step(key)
            finally:
                if prev is None:del c.MOBS[enemy]
                else:c.MOBS[enemy]=prev
            if not self.failed:
                if bat:
                    self.mana=min(self.mx-1-.3*self.heart,self.mana+3000)
                    self.burned['SpiritControl']+=50
                else:
                    self.gold+=20
                    self.burned['BodyControl']+=40
            return
        super().step(key)

def _fast(z):
    z=z.copy();z.__class__=Fast
    return z

def prefixes(v):
    if hasattr(v,'fastp'):return v.fastp
    opts=[]
    for h in (9,8,7,6,5,4,3,2,1,0):
        for b in (4,3,5,2):
            z=f.east(v.s,b,h,3,True,10,2)
            if not z or z.failed:continue
            z.run('E').go((70,50),'TT',(67,50),'EE',ALTAR)
            if z.failed:continue
            if z.heart==h:opts.append(Fast(v,z))
            break
    v.fastp=opts
    return opts

def starts(v,old=False):
    for y in prefixes(v):
        for s in (4,6,8):
            if y.pts+y.spirit<s:continue
            z=y.copy().stats(b=99,s=s,order='ET').go((66,46),'E')
            if not old and v.lv(ELDER,'R')<8:yield z.copy()
            if not z.failed:
                q=z.copy().go(MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
                if not q.failed:
                    if not old:
                        alt=q.copy().go(FLY,'EE')
                        yield alt.copy()
                        if v.lv(ELDER,'R')>=8:yield alt.go((71,44),'E')
                    q.go('T',FLY,'TE')
                    if not q.failed:yield q

def east(v):
    for r in starts(v):
        if r.failed:continue
        r.go((79,52),'EEE',(80,56),'E',(82,56),'T',(86,58),'TT')
        z=r.go(WOLF,'T',EAST)
        if z.failed:yield z; continue
        for s in (z.spirit,9):
            if s==z.spirit and z.spirit>=9:continue
            y=z.copy().stats(b=99,s=s,order='ET')
            y.go((97,56),'EE',(96,55),'EE').heal((94,55)).go(BEAST,'T')
            yield y
def sewer(v):
    limit=min(80,max(1,ceil((2175-v.xp(SEWER,'E'))/20)))
    options=[]
    for z in east(v):
        z.checkpoint=sum(z.used[p,'T'] for p in (BEAST,WOLF,(82,56),(86,58)))
        if z.used[BEAST,'T']:z.checkpoint+=2
        z.checkpoint+=int(z.used[(94,55),'E']>0)+.01*(z.pos[0] if z.pos[1]>=59 and not z.used[(94,55),'E'] else 150-z.pos[1])
        if z.failed:options.append(z);continue
        z.checkpoint=10
        r=c.advance(z,SEWER,'E',limit)
        options.append(r)
        loose=z.copy().go(PAWN,'E',MANA)
        if not loose.failed:
            c._shops(loose,[MANA]*2)
            options.append(c.advance(loose,SEWER,'E',limit))
        q=z.copy().go(VILLAGERS[2],'T',PAWN,'E',MANA)
        if not q.failed:
            c._shops(q,[MANA]*4)
            options.append(c.advance(q,SEWER,'E',limit))
        if z.gold>=12:
            q=c._shops(z.copy(),[MANA])
            options.append(c.advance(q,SEWER,'E',limit))
    if any(z.used[SEWER,'E'] for z in options):return c.best(options,SEWER,'E')
    return max(options,key=lambda z:(z.used[BEAST,'T']+z.used[WOLF,'T']+z.checkpoint*.025+z.heart*.12+float(z.used[BEAST,'T']>0)*.012*(52-z.pos[1]),-z.ticks),default=None)

def potions(v):
    opts=[]
    for z in prefixes(v):
        y=z.copy().stats(b=6,s=7,h=30,order='ER').go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
        if not y.failed:
            opts.append(c.advance(y,ELDER,'R',max(1,ceil((5850-v.xp(ELDER,'R'))/20))))
    return c.best(opts,ELDER,'R')

def simulate(a,keys):
    v=view(a)
    z=getattr(v,'_fast',None)
    if z and z.keys==keys:return z
    for prefix in sorted(prefixes(v)+c.prefixes(v),key=lambda z:-len(z.keys)):
        if keys.startswith(prefix.keys):
            return _fast(prefix).go(keys[len(prefix.keys):])
    raise ValueError('Unrecognized fast_city prefix for this snapshot')

def _speak(v,point,target,key='R'):
    left=max(1,ceil((7.5*target*(target+19)-v.xp(point,key))/20))
    opts=[]
    for y in prefixes(v):
        if y.heart<1:continue
        for s in (4,6,8):
            r=y.copy().stats(h=99,s=s,order='ER').go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE',FLY,'EE',MINE,'E')
            if r.failed:continue
            opts.append(c.advance(r,point,key,left))
    return c.best(opts,point,key)

def play(v,villager=14,early=False):
    v=view(v)
    if v.skills['GhostVision']:return None,'done'
    if v.skills['PotionAffinity']<2 and v.lv(ELDER,'R')<20 and v.lv(SEWER,'E')<10:
        z=potions(v)
        if z:return z,'Potions'
    if v.lv(SEWER,'E')<10:return sewer(v),'East'
    if early and v.lv(SMITH,'R')<15:return _speak(v,SMITH,15),'Forge'
    if v.skills['ManaKill']<2:return _speak(v,CAPORAL,10 if not v.skills['ManaKill'] else 21),'Caporal'
    if early and v.skills['ManaKill']<3:return _speak(v,CAPORAL,31),'Mana3'
    if early and v.skills['MaxHealth']<1:return _speak(v,PRIEST,7),'Priest'
    if v.lv(SEWER,'E')<20:return _speak(v,SEWER,20,'E'),'Return sewer'
    town=_town(v)
    if v.skills['VillagerAffinity']<villager:
        y=_bonfire(v,town)
        if y:return y,'Town'
    defense=17 if early else 9
    if v.skills['DefenseEfficiency']<defense:
        y=_defense(v,town or _defstart(v),defense)
        if y:return y,'Samurai'
    z=_swamp(v,town)
    if z:return z,'Swamp'
    return c._necro(v),'Necro'

def choose(a):
    v=view(a)
    if v.skills['GhostVision']:return None
    z,label=play(v)
    if z is None:raise ValueError('unavailable route: '+label)
    v._fast=z
    return z.info(label,'Train through east and swamp')

def demo(a,n=250,interval=10):
    import tas_chain_test as tt
    import time
    start=time.time()
    total=0
    last=''
    for j in range(n):
        v=view(a)
        z,label=play(v)
        if not z:
            print(j,label,total,time.time()-start)
            break
        total+=z.ticks/60
        if label!=last or j%interval==0 or j==n-1:
            print(j,label,z.pos,z.failed, 'B/S/H',z.body,z.spirit,z.heart, 'hp',round(z.hp,1),'mp',int(z.bank()), 'kills',v.skills['VillagerAffinity'], z.used[(83,71),'T'],z.used[(79,74),'T'],z.used[NECRO,'R'], 'sewer',z.used[SEWER,'E'],v.lv(SEWER,'E'),'sc',v.skills['SpiritControl'], 'time',int(z.ticks/60),int(total),round(time.time()-start,1),flush=True)
        last=label
        tt.city_xp(a,v.rows,z,20,True)
        if z.used[ELDER,'R']:a['SkillsData']['Skills']['PotionAffinity']['Lvl']=sum(v.lv(ELDER,'R')>=n for n in (8,20,35,47,56))
    return total

def _rich(v):
    seen=set()
    for y in c.prefixes(v):
        if y.sword<.5 or y.keys in seen:continue
        seen.add(y.keys)
        for spirit in (4,5):
            z=_fast(y).stats(b=99,s=spirit,order='ET').go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEET',FLY,'TE')
            if z.failed:continue
            z.go(ALTAR).stats(b=99)
            if z.failed:continue
            low=z.copy().go(MINE,'E')
            if not low.failed:yield low
            z.go(FLY,'T'*max(0,ceil((24+2*v.skills['MaxHealth']-z.hp)/2)),MINE,'E')
            if not z.failed:yield z

def _town(v):
    opts=[]
    for base in list(_rich(v))+c.starts(v,'sewer'):
        if base.bank()<1800:continue
        r=_fast(base).go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=99)
        if r.failed:continue
        if r.gold<12:r.go(PAWN,'E')
        r.go(VILLAGERS[1],'T',MANA,'E',VILLAGERS[2],'T',VILLAGERS[3],'T')
        if not r.failed:opts.append(r)
    return opts

def _bonfire(v,town):
    opts=[]
    for z in town:
        n=z.loot['hats']
        if n<2:continue
        q=z.copy().go(CITY_ALTAR).stats(h=99)
        q.go(SEWER,'E')
        if q.pos!=MINE:continue
        q.go(BONFIRE,'E'*n)
        if not q.failed:opts.append(q)
    return min(opts,key=lambda z:(z.ticks+130)/z.burned['VillagerAffinity'],default=None)

def _kitted(v,town):
    for z in town:
        y=z.copy().go(PAWN,'E',CITY_ALTAR)
        if y.failed:continue
        for h in (1,4,7,10):
            r=y.copy().stats(h=h,s=9,b=99,order='ERT')
            if r.failed:continue
            n=min(7,max(0,66-r.gold))
            if n and r.gold+n>=66:r.go(VILLAGERS[1],'R'*n)
            if r.failed:continue
            yield r

def _swamp(v,town):
    routes=[]
    opts=sorted(_kitted(v,town),key=lambda z:(-z.gold,-z.heart,-z.sword,-z.hp,-z.bank(),z.ticks))
    candidates={}
    for r in opts:
        cmp=(r.heart,r.sword,r.eaten<2)
        if cmp in candidates:continue
        candidates[cmp]=r
    for r in candidates.values():
        for n in (1,2,3,0):
            y=r.copy()
            c._shops(y,[MANA]*max(1,n)+[SHIELD,BOOTS]+([SWORD] if not n else [])+[LIFE]*4)
            if not y.boots:continue
            y.go(BEAST,'T',(94,55),'EEE',(96,55),'EE',(97,56),'EE',EAST).stats(b=99)
            y.go(WOLF,'T',EAST).stats(b=99)
            y.checkpoint=1
            if y.failed:routes.append(y);continue
            y.checkpoint=2
            y.go(BAT,'T',(88,70),'T')
            if y.failed:routes.append(y);continue
            y.checkpoint=3
            y.go((83,71),'T')
            if y.failed:routes.append(y);continue
            y.checkpoint=4
            y.heal((82,72))
            if y.failed:routes.append(y);continue
            for bat in (True,False):
                z=y.copy()
                if bat:z.go((79,68),'T')
                z.go((79,74),'T')
                if z.failed:routes.append(z);continue
                z.checkpoint=5
                z.go((89,81),'EEE')
                routes.append(c.advance(z,NECRO,'R',max(1,ceil((2175-v.xp(NECRO,'R'))/20))))
    if any(r.used[NECRO,'R'] for r in routes):return c.best(routes,NECRO,'R')
    return max(routes,key=lambda r:(r.checkpoint+(r.eaten<2 and r.checkpoint>=4)*.5, r.failed=='mana' if r.checkpoint>=4 else 0,-r.ticks),default=None)


def _defense(v,town,goal=9):
    xp=v.a['SkillsData']['Skills']['DefenseEfficiency']['Xp']
    speak=v.lv(SAMURAI,'R')<12
    n=ceil((2790-v.xp(SAMURAI,'R'))/20) if speak else ceil((f.skillxp(goal)-f.skillxp(v.skills['DefenseEfficiency'])-xp)/50)
    k='R' if speak else 'E'
    opts=[]
    for z in sorted(town,key=lambda t:(-t.heart,-t.bank()))[:14]:
        r=z.copy().go(PAWN,'E',CITY_ALTAR).stats(s=9,h=99,order='ER')
        for count in (1,2,3):
            y=c._shops(r.copy(),[MANA]*count)
            y.go(SEWER,'E')
            if y.failed or y.pos!=MINE:continue
            y.go((57,60),'EE',(59,68),'EEE',SAMURAI)
            if y.failed:continue
            z2=c.advance(y,SAMURAI,k,min(n,90 if speak else y.gold))
            if z2.used[SAMURAI,k]:opts.append(z2)
    return c.best(opts,SAMURAI,k)


def _defstart(v):
    # Sell two hats before attempting all four. The first samurai conversations
    # unlock Medicine, which makes surviving the full trip much easier.
    opts=[]
    for base in c.starts(v,'sewer'):
        if base.bank()<1900:continue
        r=_fast(base).go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=99)
        r.go(VILLAGERS[1],'T')
        if not r.failed:opts.append(r)
    return opts
