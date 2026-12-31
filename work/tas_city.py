"""Read-only city route construction for Stuck in Time.

Inputs are decoded save snapshots. Outputs are keyboard strings, not writes.
Rooms and base crossing costs come from the installed game via the offline
terrain import in tas_forest. All unlocks and XP come from the supplied data.
Combat and potion numbers are projections, not guarantees about game state.
"""
from collections import Counter
from math import ceil, inf, floor
from heapq import heappush, heappop
import tas_forest as forest
import tas_geometry as tr

SEWER, MINE, GHOST = (72,28), (65,45), (91,32)
ASSASSIN, CHANCELLOR = (93,27), (63,12)
CAPORAL, SMITH, PRIEST = (58,31), (68,34), (67,29)
NECRO, BONFIRE = (88,78), (66,56)
ALTAR, CITY_ALTAR = (67,46), (76,30)
PAWN, MANA, LIFE, SWORD, SHIELD, BOOTS = (80,29), (82,31), (83,31), (84,31), (85,31), (86,32)
VILLAGERS = [(71,31), (80,33), (87,33), (87,29)]
EAST = (94,59)
SAMURAI = (67,66)
DIRECT = {'W':(0,-1),'A':(-1,0),'S':(0,1),'D':(1,0)}
BARRIERS = {'EnemyLvl4','EnemyLvl5','EnemyLvl6Hydra','FenceMoldy'}
GATES = {'Guards':'HasPassword','ChancelorBarrels':'ChancelorGhostHasSpoken',
         'SecretPassageMountain':'EndCristal01'}
MOBS = {
    # base cost, XP, attack, interval in mana, affinity, maximum kills
    'EnemyLvl1': (100,150,1,50,'Rodent',10),
    'EnemyLvl2': (1000,1000,1,50,'Critter',1),
    'EnemyLvl3': (1000,1000,1,50,'Critter',2),
    'EnemyLvl4': (7500,7000,2,70/1.5,'Beast',1),
    'EnemyLvl5': (4000,3000,1.5,50,'Critter',1),
    'EnemyLvl6Hydra': (20000,7000,2,50,'',1),
    'FenceMoldy': (350,200,.01,8000,'',1),
    'OldMan': (4000,5000,3,80/1.5,'',1),
    'MineShaft': (300,150,.01,8000,'',3),
    'Villager': (3000,3500,1.5,50,'Villager',1),
    'Priest': (3000,5000,2,70/1.5,'',1),
    'ChancellorAssassin': (15000,5000,1.3,50,'',inf),
    'Chancellor': (20000,9000,3,50,'',inf),
    'Samurai': (10000,7000,3,50,'',1),
}
SHOP = {MANA:12, LIFE:12, SWORD:12, SHIELD:15, BOOTS:15}
level=tr.level

class View:
    def __init__(self,a):
        self.a=a
        self.skills=Counter({k:int(v.get('Lvl',0)) for k,v in a['SkillsData']['Skills'].items()})
        self.s=forest.parse(a)
        self.rows={}
        for key in ('ElementData','TerrainData'):
            for row in a[key]:
                p=(int(row['X']),int(row['Y']))
                if bool(tr.elements.get(p))==(key=='ElementData'):self.rows[p]=row
        self.opened={g for g,flag in GATES.items() if a['PlayerData'].get(flag)}
        self.books=int(a['PlayerData'].get('MountainMapResearch',0))
        self.paths={}
    def xp(self,p,k):
        return self.rows.get(p,{}).get({'T':'FXp','E':'IXp','R':'SXp','C':'CXp'}[k],0)
    def lv(self,p,k):
        return level(self.xp(p,k))

def parse(a):
    return a if isinstance(a,View) else View(a)

def _blocked(p, opened):
    if p not in tr.terrain:return True
    e=tr.elements[p]
    if not e:return tr.terrain_costs[tr.terrain[p]]==inf
    return e in tr.permanent_walls or (e in tr.conditional_walls and e not in opened and p not in opened)

def path(a, start, end, *, opened=(), defeated=(), boots=False, fight=False):
    """Cheapest walking path by initial tile costs. No implicit sewer travel.
    If fight=True, insert T before leaving any unavoidable blocking monster.
    No final T is added on the destination, even if it is a monster.
    """
    a=parse(a)
    start,end=tuple(start),tuple(end)
    opened=frozenset(opened)|a.opened
    defeated=frozenset(map(tuple,defeated))
    cache=start,end,opened,defeated,boots,fight
    if cache in a.paths:return a.paths[cache]
    todo=[(0,start,'')]
    dist={start:0}
    while todo:
        cost,p,keys=heappop(todo)
        if p==end:
            a.paths[cache]=keys
            return keys
        if cost>dist[p]:continue
        e=tr.elements[p]
        monster=e in BARRIERS and p not in defeated
        if monster and not fight:continue
        base=tr.crossing(p,boots,a.books,p in defeated or monster)
        cost+=base/(1+a.lv(p,'C')/20)**.8
        if monster:
            cost+=MOBS[e][0]/24/(1+a.lv(p,'T')/20)**.8
            keys+='T'
        for key,(dx,dy) in DIRECT.items():
            r=p[0]+dx,p[1]+dy
            if cost>=dist.get(r,inf) or _blocked(r,opened):continue
            dist[r]=cost
            heappush(todo,(cost,r,keys+key))
    raise ValueError(f'No open path from {start} to {end}')

def efficiency(body, levels):
    base=sum(3*.75**(i//5) for i in range(levels))
    return min(.90,(base+body+sum(2*.66**(0 if i<2 else 1+(i-2)//4) for i in range(body)))/100)

class Run:
    """Continue a simulated forest prefix. A failed action is retained in keys.
    This permits training familiarity on every affordable action on the way.
    """
    def __init__(self,v,r=None):
        self.v=v
        self.s=v.skills
        r=r or forest.Route(v.s)
        self.__dict__.update(r.__dict__)
        self.opened=set(v.opened)
        self.defeated={p for (p,k),n in self.used.items() if k=='T' and
                       tr.elements.get(p) in MOBS and n>=MOBS[tr.elements[p]][-1]}
        self.boots=False
        self.big=self.health=self.forge=self.gold=0
        if self.loot['rats']==20 and self.s['RodentCape']:
            self.loot['rats']=0
            self.shield=self.s['RodentCape']
        self.reason=''
        self.checkpoint=0
        self.burned=Counter()
        self.arrival=None
    def copy(self):
        r=object.__new__(Run)
        r.__dict__=self.__dict__.copy()
        for k in ('x','loot','used','opened','defeated','burned'):setattr(r,k,getattr(self,k).copy())
        return r
    def lv(self,p,k):
        return level(self.v.xp(p,k)+self.x[p,k])
    def atk(self):
        return ((1+self.body*.5+.1*min(self.body,self.s['BodyControl']))*
                (1+self.sword+.1*self.forge)+.1*self.s['HandToHand'])
    def heal(self,p):
        if self.failed:return self
        if self.s['EatThem'] and self.eaten<2*self.s['EatThem'] and self.hp<22+2*self.s['MaxHealth']:
            self.go(p,'T'+'E'*(int(tr.elements[p][-1])-1))
            self.go('T'*max(0,ceil((24+2*self.s['MaxHealth']-self.hp)/2)))
        else:self.go(p,'E'*int(tr.elements[p][-1]))
        return self
    def bank(self):
        return self.mana+(self.pots*500+self.big*2500)*(1+.15*self.s['PotionAffinity'])
    def info(self,action,reason):
        info=forest.Route.info(self)
        info.update(phase='city',action=action,reason=reason,pos=self.pos,boots=self.boots,
                    health=self.health,big=self.big,forge=self.forge,gold=self.gold,
                    defeated=sorted(self.defeated),opened=sorted(self.opened),
                    failure=self.failed,attack=round(self.atk(),3),assassin_spent=self.arrival)
        return info
    def go(self,*parts):
        for part in parts:
            if self.failed:break
            if isinstance(part,str):
                keys=part
            else:
                keys=path(self.v,self.pos,part,opened=self.opened,defeated=self.defeated,
                          boots=self.boots,fight=True)
            for key in keys:
                if self.failed:break
                if key!=' ':self.step(key)
        return self
    def stats(self,b=0,s=0,h=0,order='TER'):
        for k in order:
            need={'T':b-self.body,'E':s-self.spirit,'R':h-self.heart}[k]
            self.go(k*max(0,min(self.pts,need)))
        return self
    def drink(self):
        if self.pots:self.pots-=1;value=500
        elif self.big:self.big-=1;value=2500
        else:return
        self.mana+=min(value*(1+.15*self.s['PotionAffinity']),.895*self.mx)
    def step(self,key):
        v=self.v;p=self.pos;s=self.s
        e=tr.elements[p] or ''
        k='C' if key in DIRECT else key
        n=self.used[p,k]
        lv=self.lv(p,k)
        dest=None
        damage=reward=gain=0
        interval=50;cap=1
        speed=1+.3*self.heart
        if k=='C':
            dx,dy=DIRECT[key]
            dest=p[0]+dx,p[1]+dy
            if _blocked(dest,self.opened):raise ValueError(('blocked',dest,tr.elements.get(dest)))
            c=tr.crossing(p,self.boots,v.books,p in self.defeated)
            if c>=100000:raise ValueError(('unfought monster',p))
        elif e=='AltarGreen':
            if not self.pts:raise ValueError('Attempt to spend unavailable points')
            c=75
        elif k=='T' and e.startswith('Fireflies'):
            if not s['EatThem'] or not n and self.eaten>=2*s['EatThem']:raise ValueError('EatThem unavailable')
            c=250
        elif k=='T':
            c,reward,damage,interval,aff,cap=MOBS[e]
            if n>=cap:raise ValueError(('depleted fight',p))
            if aff:reward*=1+.1*s[aff+'Affinity']
            if p==ASSASSIN and n:reward=0
            if p==CHANCELLOR and 'CastleDoor' not in self.opened:raise ValueError('Chancellor absent')
            gain=reward*s['ManaKill']/50
        elif k=='R':
            if p==GHOST:
                c=4000 if self.spent>5900 and s['GhostVision'] else 88
            elif p==SAMURAI:c=200
            elif p in [SMITH,CAPORAL,NECRO,PRIEST,*VILLAGERS]:c=300
            elif p in SHOP:c=200
            else:raise ValueError(('unexpected Speak',p))
        elif p==(53,48) and self.loot['bats']>0:c=200
        elif p==MINE:c=800 if self.lv(SEWER,'E')>=3 else 88
        elif p==SEWER:c=800 if lv>=20 else 300
        elif p in SHOP or p==PAWN:c=250
        elif p==SAMURAI:
            if self.lv(p,'R')<12 or self.gold<1:raise ValueError('Samurai requires speech 12 and a coin')
            c=400
        elif p==SMITH:c=400
        elif e=='BarrelMana' or e=='WoodPile':c=120
        elif e in ('WoodPile_Shield','Chest01'):c=150
        elif p==BONFIRE:
            if not self.loot['hats'] and not self.loot['tails']:raise ValueError('no loot to burn')
            c=200;reward=200
        elif e.startswith('Fireflies'):
            if n>=int(e[-1]):raise ValueError(('empty fireflies',p))
            c=100;gain=500+50*s['FireflyFriend'];reward=75*(1+s['FireflyFriend'])
        else:raise ValueError(('unexpected Interact',p,e))
        c/=(1+lv/20)**.8
        if k=='T':c/=self.atk()
        if k=='R':c/=1+.1*s['DirtyJokes']
        self.keys+=key
        ticks=ceil(c/speed)
        if p==ASSASSIN and k=='T' and not n:
            self.arrival=round(self.spent+c,1)
            if self.spent+c>5900:
                self.failed='assassin deadline'
                return
        while (self.pots or self.big) and ticks>1 and self.mana-(ticks-1)*speed<=self.mx*.1:
            self.drink()
        if self.mana-(ticks-1)*speed<=0:
            self.failed='mana'
            self.ticks+=max(1,ceil(self.mana/speed))
            return
        if damage:
            residual=self.shield
            eff=efficiency(self.body,s['DefenseEfficiency'])
            hits=floor((self.timer+speed*(ticks-int(n+1>=cap))+1e-8)/interval)
            self.timer=(self.timer+speed*ticks)%interval
            for _ in range(hits):
                blocked=damage*eff if residual>0 else 0
                residual-=blocked*(1-v.a['PlayerData'].get('DefenseParry',0))
                self.hp-=damage-blocked
                if self.hp<=1e-7 and self.health:self.hp=10;self.health-=1
                if self.hp<=1e-7:
                    self.failed='hp'
                    self.ticks+=ticks
                    return
        else:self.timer=0
        self.mana=min(self.mx-speed,self.mana-c+gain)
        self.spent+=c
        self.ticks+=ticks
        self.low=min(self.low,self.mana)
        self.x[p,k]+=14*(1 if n else 3)/(1+lv//10/3 if k=='R' else 1)
        self.used[p,k]+=1
        self.pts+=forest.score(self.xp+reward)-forest.score(self.xp)
        self.xp+=reward
        if dest:self.pos=dest
        elif e=='AltarGreen':
            self.pts-=1
            if k=='T':self.body+=1;self.hp=min(24+2*s['MaxHealth'],self.hp+2)
            if k=='R':self.heart+=1
            if k=='E':self.spirit+=1;self.mx+=200+100*int(self.spirit<=s['SpiritControl'])
        elif k=='T' and e.startswith('Fireflies'):
            self.eaten+=1;self.hp=min(24+2*s['MaxHealth'],self.hp+2)
        elif k=='T':
            if n+1>=cap:self.defeated.add(p)
            if p==ASSASSIN:self.opened.add('CastleDoor');self.gold+=10
            if p==PRIEST:self.pots+=2
            if e=='OldMan':self.gold+=15
            if p==MINE:self.loot['bats']+=1
            if e in ('EnemyLvl2','EnemyLvl3','EnemyLvl5'):self.loot['tails']+=1
            if e in ('Villager','EnemyLvl4'):self.loot['hats']+=1
        elif k=='R':
            if p in VILLAGERS and n<7:self.gold+=1
        elif p==(53,48):self.loot['bats']-=1;self.pots+=1
        elif p==MINE and self.lv(SEWER,'E')>=10:self.pos=SEWER
        elif p==SEWER and lv>=20:self.pos=MINE
        elif e=='BarrelMana' and not n:self.pots+=1
        elif e=='Chest01':self.sword=.5
        elif p==BONFIRE:
            if self.loot['hats']:
                self.loot['hats']-=1
                self.burned['VillagerAffinity']+=115
            else:
                self.loot['tails']-=1
                self.burned['CritterAffinity']+=75
        elif p==PAWN:
            self.gold+=int(15*self.loot['hats']+self.loot['tails']+self.loot['rats']*.2)
            for loot in ('hats','tails','rats'):self.loot[loot]=0
        elif p in SHOP:
            price=SHOP[p]-min(5,self.lv(p,'R')//10)
            if self.gold<price or n>=5:raise ValueError(('unaffordable purchase',p,n))
            self.gold-=price
            if p==MANA:self.big+=1
            if p==LIFE:self.health+=1
            if p==SHIELD:self.shield=7
            if p==SWORD:self.sword=.8;self.forge=0
            if p==BOOTS:self.boots=True
        elif p==SAMURAI:self.gold-=1
        elif p==SMITH:
            if self.lv(p,'R')<15 or not self.sword or self.gold<5+self.forge:
                raise ValueError('cannot forge')
            self.gold-=5+self.forge
            self.forge+=1
        if self.mana<=self.mx*.1:self.drink();self.mana=min(self.mx,self.mana)
        if self.mana<=0:self.failed='mana'


def prefixes(v):
    """Variants of forest.east with remaining fireflies saved for the exit."""
    if hasattr(v,'prefixes'):return v.prefixes
    v.prefixes=[]
    s=v.s
    for h in (1,2,3,4,6,8):
        for b in (4,3,5,2):
            z=forest.east(s,b,h,3,True,10,2)
            if not z or z.failed:continue
            z.run('E').go((70,50),'TT')
            if z.failed:continue
            variants=[z.copy().go((67,50),'EE',ALTAR),
                      z.copy().go((67,50),'EE',(71,44),'E',ALTAR),
                      z.copy().go((71,44),'E',ALTAR)]
            for trial in variants:
                if not trial.failed:v.prefixes.append(Run(v,trial))
            break
    return v.prefixes


def starts(v,travel='east'):
    key='starts_'+travel
    if hasattr(v,key):return getattr(v,key)
    routes=[]
    for z in prefixes(v):
        for spirit in (4,6,8,10,12):
            if spirit>z.spirit+z.pts:continue
            if travel=='mine' and z.sword>.2:continue
            r=z.copy().stats(b=90,s=spirit,order='ET').go((66,46),'E')
            if r.failed:continue
            if r.used[(67,50),'E']==1:r.go((67,50),'EE')
            variants=[r,r.copy().go((60,46),'EEE')]
            if travel=='sewer' and v.skills['EatThem']:variants.append(r.copy().heal((60,46)))
            if spirit>=5 and travel!='mine':
                for n in [1,2]:
                    q=r.copy().go(MINE,'TTT',(60,46),'E'*n,(52,48),'EEE',(53,48),'EEE',
                                  (60,46),'E'*(3-n))
                    if not q.failed:
                        variants.append(q)
                        if travel=='sewer' and v.skills['EatThem'] and n==1:
                            k=r.copy().go(MINE,'TTT',(60,46),'E',(52,48),'EEE',(53,48),'EEE','T',
                                          (60,46),'TE')
                            if not k.failed:
                                variants.append(k.copy())
                                k.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-k.hp)/2)))
                                variants.append(k)
                        break
            for y in variants:
                if y.failed:continue
                if travel=='mine':y.go(MINE)
                elif travel=='sewer':y.go(MINE,'E')
                if not y.failed:routes.append(y)
    # Keep distinct attack, speed and mana tradeoffs, avoiding duplicate plans.
    kept=[]
    for y in sorted(routes,key=lambda q:q.ticks):
        if any(f.eaten<=y.eaten and f.gold>=y.gold and f.heart>=y.heart and f.atk()>=y.atk() and f.bank()>=y.bank()
               and f.hp>=y.hp and f.mx>=y.mx and f.spent<=y.spent for f in kept):continue
        kept.append(y)
    setattr(v,key,kept)
    return kept

def _east(v):
    for r in starts(v):
        z=r.copy().heal((79,52)).go((80,56),'E',(82,56),'T',(86,58),'TT',(91,59),'T',EAST)
        if z.failed:yield z;continue
        z.stats(b=90)
        z.go((96,55),'EE',(97,56),'EE',(96,57),'T',EAST)
        z.stats(b=90).heal((94,55)).go((89,52),'T',(95,38),'E',(95,37),'E')
        yield z

def advance(r,point,key,limit):
    """Append up to limit affordable training actions."""
    z=r.copy().go(point)
    for _ in range(max(0,limit)):
        if z.failed:break
        y=z.copy().go(key)
        if y.failed:
            if not z.used[point,key]:z=y
            break
        z=y
    return z

def best(opts,p,k):
    return max(opts,key=lambda z:(z.used[p,k]>0, (z.used[p,k]+2)/(z.ticks+90)
               if z.used[p,k] else (z.checkpoint,-z.ticks,z.bank())),default=None)

def _town(v,goal):
    """Reach a city's shop or a trainer. Sell available hats conservatively."""
    for base in starts(v,'sewer'):
        r=base.copy()
        if goal in (SMITH,CAPORAL,PRIEST):
            yield r
            continue
        r.go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=90)
        if not r.failed:r.go(VILLAGERS[1],'T',PAWN,'E',MANA)
        if r.failed or r.gold<12:
            yield r
            continue
        r.go('E')
        if goal==GHOST:
            if r.gold>=12:r.go('E')
            r.go(GHOST)
            yield r
            continue
        if goal==ASSASSIN:
            yield r
            continue
        # Use four hats and a few donations to cover boots and potions.
        r.go(VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E')
        if not r.failed:
            r.go(CITY_ALTAR).stats(b=90)
        yield r

def _shops(r,order):
    for point in order:
        if r.failed:break
        if r.gold>=SHOP[point] and r.used[point,'E']<(5 if point in (MANA,LIFE) else 1):
            r.go(point,'E')
    return r

def _trainer(v,p,goal):
    limit=min(99,max(1,ceil((7.5*goal*(goal+19)-v.xp(p,'R'))/18)))
    options=[]
    for z in _town(v,p):
        if z.failed:continue
        options.append(advance(z,p,'R',limit))
        if p==PRIEST:continue
        priest=z.copy().go(PRIEST,'T')
        if not priest.failed:options.append(advance(priest,p,'R',limit))
    return best(options,p,'R')

def _ghost(v):
    opts=[]
    for z in _town(v,GHOST):
        if z.failed:continue
        while z.spent<5950 and not z.failed:z.go('R')
        if not z.failed:opts.append(z.go('R'))
    return max(opts,key=lambda z:(not z.failed,z.bank(),-z.ticks),default=None)

def _sewer(v):
    opts=[]
    limit=min(80,max(1,ceil((2175-v.xp(SEWER,'E'))/20)))
    for z in _east(v):
        if z.failed:
            z.checkpoint=sum(z.used[p,'T'] for p in [(91,59),(89,52),(82,56),(86,58)])+.01*(z.pos[0] if z.pos[1]>=59 else 150-z.pos[1])
            opts.append(z)
            continue
        z.checkpoint=7
        direct=advance(z,SEWER,'E',limit)
        opts.append(direct)
        r=z.copy().go(VILLAGERS[2],'T',PAWN,'E',MANA)
        if not r.failed:
            _shops(r,[MANA]*3)
            opts.append(advance(r,SEWER,'E',limit))
    return best(opts,SEWER,'E')

def _necro(v):
    routes=[]
    for z in _town(v,NECRO):
        z.checkpoint=sum(z.used[p,'T'] for p in VILLAGERS)
        if z.failed:
            routes.append(z)
            continue
        # Extra gold from seven donations per villager. Buy only within budget.
        need=75 if z.gold>=68 else 63 if z.gold>=56 else 51
        if z.gold<need:z.go(VILLAGERS[1],'R'*min(7,need-z.gold))
        _shops(z,[MANA]+([MANA] if v.lv((88,70),'T')<6 else [])+[BOOTS]+[LIFE]*5)
        if z.failed or not z.boots:routes.append(z);continue
        z.checkpoint=5
        z.go((95,37),'E',(95,38),'E',(89,52),'T')
        if z.failed:routes.append(z);continue
        z.checkpoint=6
        z.go((94,55),'EEE',(96,55),'EE',(97,56),'EE',EAST).stats(b=90)
        z.go((91,59),'T',EAST).stats(b=90)
        if z.failed:routes.append(z);continue
        z.checkpoint=7
        z.go((88,70),'T')
        if z.failed:routes.append(z);continue
        z.checkpoint=8
        z.go((83,71),'T')
        if z.failed:routes.append(z);continue
        z.checkpoint=9
        if z.eaten<2*v.skills['EatThem']:z.checkpoint+=.7
        z.heal((82,72)).go((79,74),'T')
        if z.failed:routes.append(z);continue
        z.checkpoint=10
        z.go((89,81),'EEE')
        routes.append(advance(z,NECRO,'R',max(1,min(70,ceil((2175-v.xp(NECRO,'R'))/20)))))
    return best(routes,NECRO,'R')



def _return_sewer(v):
    # Stop on the sewer. Additional ordinary Interacts are harmless if the
    # random level crosses 20 early. Never depend on that crossing in a route.
    n=max(1,min(36,ceil((5850-v.xp(SEWER,'E'))/20)))
    return best((advance(r,SEWER,'E',n) for r in starts(v,'sewer')),SEWER,'E')

def _hats(v):
    """Use the Old Man's money instead of selling the hats, then go back."""
    options=[]
    for z in starts(v,'sewer'):
        if z.gold<12:continue
        r=z.copy().go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=90)
        if r.failed:continue
        r.go(VILLAGERS[1],'T',MANA,'E',VILLAGERS[2],'T',VILLAGERS[3],'T')
        if r.failed:continue
        r.go(CITY_ALTAR).stats(h=30)
        for priest in (False,True):
            q=r.copy()
            if priest:q.go(PRIEST,'T')
            q.go(SEWER,'E')
            if q.failed or q.pos!=MINE:continue
            q.go(BONFIRE,'EEEE')
            if q.failed:continue
            options.append(q)
            for _ in range(min(4,q.loot['tails'])):
                q=q.copy().go('E')
                if q.failed:break
                options.append(q)
    return min(options,key=lambda z:(z.ticks+300)/(460+.5*z.burned['CritterAffinity']),default=None)


def _samurai(v,goal=16):
    """Spend spare gold on permanent shield efficiency. Keep the NPC alive."""
    training=v.lv(SAMURAI,'R')>=12
    k='E' if training else 'R'
    if training:
        xp=v.a['SkillsData']['Skills'].get('DefenseEfficiency',{}).get('Xp',0)
        left=max(1,ceil((forest.skillxp(goal)-forest.skillxp(v.skills['DefenseEfficiency'])-xp)/50))
    else:left=max(1,ceil((2790-v.xp(SAMURAI,'R'))/19))
    choices=[]
    for start in starts(v,'sewer'):
        if start.heart<3 and v.skills['VillagerAffinity']>=8:continue
        z=start.copy().go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=10,s=8,h=10,order='TER')
        z.go(VILLAGERS[1],'T',PAWN,'E',MANA,'E',VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E')
        if z.failed:continue
        z.go(CITY_ALTAR).stats(s=10,h=40,order='ER')
        for count in (2,3,4):
            q=_shops(z.copy(),[MANA]*count)
            if q.failed:continue
            q.go(SEWER,'E')
            if q.pos!=MINE or q.failed:continue
            q.go((57,60),'EE',(59,68),'EEE',SAMURAI)
            if q.failed:continue
            n=min(q.gold if training else 60,left)
            for _ in range(n):
                trial=q.copy().go(k)
                if trial.failed:break
                q=trial
            if q.used[SAMURAI,k]:choices.append(q)
    return min(choices,key=lambda q:(q.ticks+300)/(q.used[SAMURAI,k]+(0 if training else 2)),default=None)

def _grow_town(v,limit):
    if v.skills['VillagerAffinity']>=limit:return None
    if v.lv(SEWER,'E')<20:
        z=_return_sewer(v)
        if z:return z.info('Return sewer','Train the return trip to the bonfire.')
    else:
        z=_hats(v)
        if z:return z.info('Village affinity','Burn four hats and spare tails for permanent XP bonuses.')

def raid_prefixes(v):
    """Fast forest variants for a rescue with the strict 5900 mana deadline.
    Skip refills when already near full. 19 rats can be sold for three gold
    instead of automatically turning into the one-point cape on rat twenty.
    """
    if hasattr(v,'raid'):return v.raid
    v.raid=[]
    for h in (0,1,2,3):
        for m in (3,4,5,6):
            r=forest.Route(v.s).run('WD'+'T'*10+'AASS')
            r.stat(99,m,h,order='ERT').run('DSTSS')
            if r.failed or r.spirit<m or r.heart<h:continue
            if r.mana<290:r.run('E')
            r.run('DDDDWWESSDDDDS')
            if r.mana<170:r.run('E')
            if r.failed:continue
            for rats in (10,9):
                z=r.copy().run('WDDD'+'T'*rats+'AA')
                z.stat(99,m,h,order='ERT').run('WWEESSAAAWWWTTWW')
                z.go((70,50),'TT',(67,50),'EEE',ALTAR)
                if not z.failed:v.raid.append(Run(v,z))
    return v.raid

def _raid(v):
    for prefix in raid_prefixes(v):
        r=prefix.copy().stats(b=99).go((66,46),'E',MINE,'E')
        if r.failed:continue
        r.go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=99).go(VILLAGERS[1],'T')
        if r.failed:continue
        # Two hats plus 19 rats cover two big potions and a sword. If the cape
        # was made, two extra coins can be obtained through conversation.
        for villages in (2,3):
            z=r.copy()
            if villages==3:z.go(VILLAGERS[2],'T')
            z.go(PAWN,'E',MANA)
            if z.failed:continue
            if villages==2 and z.gold<36 and r.spirit>=4:
                more=r.copy().go('R'*(36-z.gold),PAWN,'E',MANA,'EE',SWORD,'E',ASSASSIN,'T')
                yield more
            for pots in (1,2):
                if pots==1 and villages==3:continue
                s=z.copy().go('E'*pots)
                if s.failed:continue
                cart=([LIFE,SWORD] if s.gold>=24 else [SWORD])
                if s.gold>=12:
                    yield _shops(s.copy(),cart).go(ASSASSIN,'T')
                    if pots==2 and s.gold>=24:
                        yield _shops(s.copy(),[LIFE,LIFE]).go(ASSASSIN,'T')
                if villages==2 and pots==2 and prefix.heart>=2:
                    yield s.copy().go(ASSASSIN,'T')

def _attempts(v):
    """Price the sewer, approach, five boxes, and completed first Assassin hit."""
    if v.lv(ASSASSIN,'T')<55:yield from _raid(v)
    candidates=starts(v,'sewer')
    if len(candidates)>48:
        # Preserve fast and high-health prefixes, as well as low-mana routes
        # that can still reach the shop. Do not reprice every dominated path.
        groups=(lambda x:x.spent+15000/x.atk(),lambda x:x.ticks+12000/x.atk(),
                lambda x:x.spent-.72*x.bank()+18000/x.atk()-20*x.hp,
                lambda x:-x.bank()-40*x.hp-75*x.atk()+.6*x.spent)
        candidates=list(dict.fromkeys(z for metric in groups for z in sorted(candidates,key=metric)[:12]))
    for prefix in candidates:
        direct=prefix.copy().go(ASSASSIN,'T')
        yield direct
        if not direct.failed and direct.bank()>1500:continue
        # Only one villager is needed for a potion. Avoid extra shopping until
        # after the first kill. Five boxes have large repeat-visit discounts.
        r=prefix.copy().go(VILLAGERS[1],'T',PAWN,'E')
        if r.failed:continue
        r.go(MANA,'E',ASSASSIN,'T')
        yield r
        if not r.failed and r.bank()>1300:continue
        # Buy two potions before the boxes by selling two hats. This gives
        # enough mana to return to the shops after the rescue.
        if direct.arrival and direct.arrival>6450:continue
        extra=prefix.copy().go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=90)
        extra.go(VILLAGERS[1],'T',PAWN,'E',MANA,'EE',ASSASSIN,'T')
        yield extra
        if not extra.failed:continue
        if extra.arrival and extra.arrival<=6400:
            heals=prefix.copy().go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=90)
            heals.go(VILLAGERS[1],'TRR',PAWN,'E',MANA,'EE')
            if not heals.failed and heals.gold>=12:
                heals.go(LIFE,'E',ASSASSIN,'T')
                yield heals
                weapon=prefix.copy().go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=90)
                weapon.go(VILLAGERS[1],'TRR',PAWN,'E',MANA,'EE',SWORD,'E',ASSASSIN,'T')
                yield weapon
            gear=prefix.copy().go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=90)
            gear.go(VILLAGERS[1],'T',VILLAGERS[2],'T',PAWN,'E',MANA,'EE',LIFE,'EE',ASSASSIN,'T')
            yield gear

def _post(r,smith=None,caporal=False,training=False,spirit=0):
    """Convert gold to just enough travel potions before armor and forging."""
    if r.hp<6 and r.gold>=12 and not r.health:r.go(LIFE,'E')
    if not r.used[VILLAGERS[2],'T']:r.go(VILLAGERS[2],'T')
    r.go(VILLAGERS[3],'T')
    if not r.used[VILLAGERS[1],'T']:r.go(VILLAGERS[1],'T')
    r.go(PAWN,'E')
    if r.failed:return r
    want=1 if r.bank()>1400 else 2
    if training:
        _shops(r,[MANA,SWORD,LIFE,LIFE,SHIELD,LIFE,LIFE,LIFE])
    else:
        _shops(r,[MANA]*want+[LIFE,SHIELD,SWORD,BOOTS,LIFE,LIFE,MANA,MANA,LIFE,LIFE])
    r.go(CITY_ALTAR).stats(b=90,s=spirit,order='ET')
    if not r.failed and r.used[VILLAGERS[0],'T']==0:
        r.go(VILLAGERS[0],'T')
    if training or r.hp>10:r.go(PRIEST,'T')
    if not r.failed and smith!=0 and r.lv(SMITH,'R')>=15:
        while (not r.failed and r.gold>=5+r.forge and
               r.forge<(10 if smith is None else smith)):
            r.go(SMITH,'E')
    if caporal:r.go(CAPORAL,'R')
    if not r.failed and r.pts:r.go(CITY_ALTAR).stats(b=90,s=spirit,order='ET')
    r.go(CHANCELLOR)
    return r

def _castle(v,assassin_hits=None,smith=None,caporal=False,spirit=None):
    opts=[]
    for attempt in _attempts(v):
        if attempt.failed:
            attempt.checkpoint=1 if attempt.pos==ASSASSIN else 0
            opts.append(attempt)
            continue
        hits=[assassin_hits] if assassin_hits is not None else [1,2,3,6,10,15,20]
        for n in sorted(set(hits)):
            z=attempt.copy().go('T'*(n-1))
            if z.failed:break
            if n<=3 and v.lv(CHANCELLOR,'T')<68:
                other=_post(z.copy(),smith,caporal,True,spirit or 0)
                if not other.failed:
                    other.checkpoint=53
                    opts.append(other)
            # Price a higher-capacity variant for the first castle round trip.
            if v.lv(CHANCELLOR,'T')>=40 and v.skills['DefenseEfficiency']>=12 and spirit is None and n<=3 and z.spirit<8:
                alternate=_post(z.copy(),smith,caporal,False,8)
                if not alternate.failed and alternate.shield>=7 and alternate.spirit>=8:
                    alternate.checkpoint=53
                    opts.append(alternate)
            z.checkpoint=2
            _post(z,smith,caporal,False,spirit or 0)
            z.checkpoint=3+sum(z.used[p,'E'] for p in (MANA,SHIELD,SWORD,LIFE,SMITH))
            if not z.failed:z.checkpoint+=50
            opts.append(z)
    def key(z):
        if z.pos==CHANCELLOR and not z.failed:
            # Estimate sustainable Chancellor training per second.
            trial=z.copy()
            for _ in range(26):
                trial.go('T')
                if trial.failed:break
            q=trial.used[CHANCELLOR,'T']
            if not q:
                # A failed first strike grants no useful fight familiarity.
                # Train this round trip quickly and earn permanent Body Control.
                return 3,0,z.used[PRIEST,'T'],-z.ticks,z.hp+10*z.health
            adequate=z.mana>=20000/z.atk()/(1+v.lv(CHANCELLOR,'T')/20)**.8+75
            if q>=12:
                return 4,z.spirit>=4,adequate,z.shield>=7,z.big>0,z.pots>0,z.hp+z.health*10,z.big,z.pots,z.boots,q,-z.ticks
            if spirit and z.spirit>=spirit and z.shield>=7:
                return 3,1,q,z.health,adequate,-z.ticks
            return 3,q/(trial.ticks+60),z.boots,z.forge,-z.ticks
        if z.checkpoint>1:return 2,z.checkpoint,len(z.keys)
        if z.arrival:
            # An expired window cannot grant combat XP. Train the boxes with
            # fast runs until a viable approach appears, keeping the shop on
            # the path to improve the purchase and the final walk.
            return 1, z.used[SWORD,'E']>0, -z.ticks, -z.arrival
        return 0,len(z.keys),z.bank()
    return max(opts,key=key,default=None)

def _report(z):
    ready=not z.failed and z.pos==CHANCELLOR and 'CastleDoor' in z.opened
    trial=z.copy()
    if ready:trial.go('T'*12)
    n=trial.used[CHANCELLOR,'T']
    stable=ready and n>=12 and z.s['ManaKill']>=2
    out=z.info('Castle approach','Reserve the Chancellor for the next route segment.')
    out.update(ready=ready,stable=stable,trial_kills=n)
    return out

def castle_prefix(a,*,assassin_hits=None,smith=None,caporal=False,spirit=None):
    """Project the route up to, but excluding, the first Chancellor fight.
    Always check ready before appending any continuation. No debug shortcuts.
    """
    v=parse(a)
    if assassin_hits is not None and not 1<=assassin_hits<=99:raise ValueError('invalid hit count')
    if 'ChancelorBarrels' not in v.opened or v.lv(SEWER,'E')<10:
        return dict(phase='city',ready=False,stable=False,keys='',seconds=0,
                    action='Unlock castle approach',reason='Requires Ghost conversation and Sewer 10.')
    z=_castle(v,assassin_hits,smith,caporal,spirit)
    if not z:return dict(phase='city',ready=False,stable=False,keys='',seconds=0,
                         action='Train forest',reason='No viable prefix to the sewers yet.')
    return _report(z)

def _training(v,action,reason):
    if v.skills['HandToHand']<14:
        z=forest.train_sc(v.s)
        if z and not z.failed and z.trained:
            return forest.decision(z,'scarecrow','Improve attack before entering the city.')
    out=forest.farm(v.a)
    out.update(phase='city',action=action,reason=reason)
    return out

def choose(a):
    """Return an ordinary UI loop, or None if a castle continuation is viable.
    An approach may finish by running out of mana or health. The next decision
    must use a newly saved snapshot, including partial crossing familiarity.
    """
    v=parse(a)
    if not v.a['PlayerData'].get('HasPassword'):return forest.choose(v.a)
    if not prefixes(v):return _training(v,'Eastern forest','Build the sword and altar approach.')
    if v.lv(SEWER,'E')<3 and v.lv(MINE,'E')<17:
        opts=[advance(y,MINE,'E',min(70,max(1,ceil((4590-v.xp(MINE,'E'))/20))))
              for y in starts(v,'mine')]
        z=best(opts,MINE,'E')
        if z and z.used[MINE,'E']:
            return z.info('Mine practice','Use the inexpensive interaction before Sewer level 3.')
    if v.lv(SEWER,'E')<10:
        z=_sewer(v)
        if z and z.failed=='hp' and v.skills['HandToHand']<14:
            return _training(v,'Forest combat','Improve attack before fighting the eastern beasts.')
        if z:return z.info('City sewers','Cross the eastern road and explore the sewer until level 10.')
    elif v.lv(SMITH,'R')<10:
        z=_trainer(v,SMITH,10)
        if z:return z.info('Blacksmith','Learn Dirty Jokes to speed up conversations.')
    elif v.skills['ManaKill']<2:
        z=_trainer(v,CAPORAL,21)
        if z:return z.info('Caporal','Raise the mana refund from enemy kills to rank 2.')
    elif not v.skills['GhostVision'] and 'ChancelorBarrels' not in v.opened:
        z=_necro(v)
        if z and z.checkpoint>=7 and v.skills['VillagerAffinity']<12:
            training=_grow_town(v,12)
            if training:return training
        if z and z.failed=='hp' and z.pos in ((83,71),(79,74)):
            if v.skills['HandToHand']<14:
                return _training(v,'Hydra preparation','Raise combat XP and attack for the swamp.')
            if v.skills['ManaKill']<3:
                return _trainer(v,CAPORAL,31).info('Caporal','Fund extra healing in the swamp.')
        if z:return z.info('Necromancer','Reach the swamp and unlock Ghost Vision at speech level 10.')
    elif 'ChancelorBarrels' not in v.opened:
        z=_ghost(v)
        if z:return z.info('Chancellor ghost','Speak to the spirit after the assassination timer expires.')
    else:
        if v.lv(SEWER,'E')>=20 and 10<=v.lv(ASSASSIN,'T') and v.skills['VillagerAffinity']>=10:
            if v.skills['MaxHealth']<1:
                trainer=_trainer(v,PRIEST,7)
                if trainer:return trainer.info('Priest','Raise the maximum health limit for repeated fights.')
            if v.skills['DefenseEfficiency']<16:
                trainer=_samurai(v)
                if trainer:return trainer.info('Samurai','Trade coins for permanent shield efficiency.')
        z=_castle(v)
        if z:
            out=_report(z)
            if out['stable']:return None
            if out['ready'] and out['trial_kills']:
                z.go('T'*out['trial_kills'])
                return z.info('Chancellor practice','Train the first repeat fights before extended farming.')
            if v.lv((92,30),'C')>=12 and v.skills['VillagerAffinity']<15:
                growth=_grow_town(v,15)
                if growth:return growth
            if out['ready'] and v.skills['ManaKill']<3:
                trainer=_trainer(v,CAPORAL,31)
                if trainer:return trainer.info('Caporal','Increase mana for the return trip from the boxes.')
            if out['ready'] and v.lv(ASSASSIN,'T')>=24 and v.skills['VillagerAffinity']<20:
                growth=_grow_town(v,20)
                if growth:return growth
            if v.lv(SMITH,'R')<15:
                trainer=_trainer(v,SMITH,15)
                if trainer:return trainer.info('Blacksmith','Unlock forging to improve castle damage.')
            return z.info('Assassin approach','Train the boxes, complete the rescue, and approach the castle.')
    return _training(v,'Eastern forest','Build more stats and mana before returning to the city.')

def _simulate(a,keys):
    """Replay a planner-generated city selection in memory, for tests only."""
    v=parse(a)
    options=prefixes(v)
    if 'ChancelorBarrels' in v.opened:options=options+raid_prefixes(v)
    for prefix in sorted(options,key=lambda r:-len(r.keys)):
        if keys.startswith(prefix.keys):
            return prefix.copy().go(keys[len(prefix.keys):])
    # A forest fallback has not reached the first city altar.
    return forest.Route(v.s).run(keys)
