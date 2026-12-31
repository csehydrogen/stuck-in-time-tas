"""Adaptive Stuck in Time forest planner. Only consumes caller-provided data.
Terrain is reconstructed from game map metadata. No live file reads, writes,
Steam calls, mouse or keyboard input. RTA models 60 Hz and no bonus time.
"""
from math import ceil, floor, sqrt
from collections import Counter
from functools import lru_cache
from tas_geometry import crossing, elements, entry_blocked, level

directions={'W':(0,-1),'S':(0,1),'A':(-1,0),'D':(1,0)}
BASE='WDTTAAE SSTWWE SSEWWE DSSSTSSEE DDDDDDDDS EE AAA EE'
SHORT='WDTTAAEE SSTE WWE DSSSTSSEE DDDDDS EE'
R5='WDTTAAE SSTEWWE DDTTTAAE DSSSTSSEE DDDDDDDDSE WDEE WWEE SSASE AAA EEEEE'
EARLY4='WDTTAAE SSTEWWE DDTTAAE SSEDSTSSEE DDDDDDDDS EE AAA EEEE'
SPLIT5='WDTTAAE SSTEWWE DDTTTAAE SSEDSTSSEE DDDDDSE DDDEE AAA EEEE'
SPLIT6=SPLIT5.replace("DDTTTAAE","DDTTTTAAE").replace("DDDDDSE ","DDDDDSEE ")
HEART5='WDTTAAE SSTEWWE DDTTTTAAE SSREDSTSSEE DDDDDSE DDDEE AAA EEEE'
HEART6=HEART5.replace("DDDDDSE ","DDDDDSEE ")
RAT=(62,50)
FIRE=(66,56)
SC=(58,47)
FISH=(59,59)
GUARD=(41,47)
BEAST=(51,52)
ALT=(60,52)
SOUTH=(61,55)
WEST=(57,53)
EAST=(69,56)
MANA=(67,50)
BOTTLE=(55,66)
ELDER=(53,48)
SKILLS=('RodentAffinity','CritterAffinity','HandToHand','EatThem','PotionAffinity',
        'BodyControl','SpiritControl','Medicine','DefenseEfficiency','MaxHealth',
        'DirtyJokes','FireflyFriend','ManaKill')
def score(x):
    return int((sqrt(1+4*x/75)-1)/2)
def total(l):
    return 75*l*(l+1)
def skillxp(n):
    return sum(floor(150*(1+j**1.2)) for j in range(n))
def skilllevel(x):
    n=0
    while x>=floor(150*(1+n**1.2)):
        x-=floor(150*(1+n**1.2));n+=1
    return n
def parse(a):
    s=Counter()
    for k,z in a['SkillsData']['Skills'].items():
        s[k]=int(z['Lvl'])
        s[k,'xp']=skillxp(s[k])+z.get('Xp',0)
    for column in ('ElementData','TerrainData'):
        for z in a[column]:
            p=int(z['X']),int(z['Y'])
            if not (37<=p[0]<=74 and 43<=p[1]<=69) or bool(elements.get(p))!=(column=='ElementData'):continue
            for t,f in zip('CTER','CFIS'):
                v=z.get(f+'Xp',0)
                if v:s[p,t]=v
    return s

@lru_cache(None)
def walk(src,dst,gate=False):
    if src==dst:return ''
    from heapq import heappush,heappop
    q=[(0,src,'')]
    seen=set()
    while q:
        c,p,z=heappop(q)
        if p==dst:return z
        if p in seen:continue
        seen.add(p)
        for k,(dx,dy) in directions.items():
            r=p[0]+dx,p[1]+dy
            if r in seen or entry_blocked(r,{'OldManGate'} if gate else ()):continue
            if elements[r] in ('Guards','EnemyLvl4','EnemyLvl5','EnemyLvl6Hydra','FenceMoldy') and r!=dst:continue
            heappush(q,(c+crossing(p,defeated=p==BEAST),r,z+k))
    raise ValueError((src,dst))

class Route:
    def __init__(self,s,roll=14,verbose=False):
        self.s=s
        self.x=Counter()
        self.roll=roll
        self.pos=(61,51)
        self.keys=''
        self.hp=6+2*s['Medicine']
        self.mana=500
        self.mx=500
        self.pts=self.xp=self.body=self.spirit=self.heart=self.ticks=self.timer=self.spent=0
        self.sword=self.shield=self.pots=self.eaten=self.burns=self.tails=self.trained=self.talks=0
        self.failed=None
        self.low=500
        self.loot=Counter()
        self.used=Counter()
        self.verbose=verbose
    def copy(self):
        obj=object.__new__(Route)
        obj.__dict__=self.__dict__.copy()
        for k in ('x','loot','used'):setattr(obj,k,getattr(self,k).copy())
        return obj
    def run(self,keys):
        for k in keys:
            if self.failed:break
            if k!=' ':self.step(k)
        return self
    def go(self,*parts):
        for part in parts:
            if self.failed:break
            if isinstance(part,str):self.run(part)
            else:self.run(walk(self.pos,part,bool(self.loot['key'])))
        return self
    def add(self,y):
        self.pts+=score(self.xp+y)-score(self.xp)
        self.xp+=y
    def stat(self,b=0,s=0,h=0,order='RETT'):
        if self.failed:return self
        needs={'T':b-self.body,'R':h-self.heart,'E':s-self.spirit}
        for k in order:
            n=max(0,min(self.pts,needs[k]))
            self.run(k*n)
        return self
    def step(self,k):
        s=self.s;p=self.pos;e=elements[p] or ''
        action='C' if k in directions else k
        key=p,action
        lv=level(s[key]+self.x[key])
        cnt=self.used[key]
        fs=self.used[p,'T']
        fly=e.startswith('Fireflies')
        cap=(int(e[-1]) if fly else 1)
        gain=reward=damage=0
        rate=50
        last=True
        dest=None
        if action=='C':
            dx,dy=directions[k];dest=p[0]+dx,p[1]+dy
            if entry_blocked(dest,{'OldManGate'} if self.loot['key'] else ()):
                self.failed='blocked';return
            c=crossing(p,defeated=fs>0 and (e!='EnemyLvl3' or fs==2))
            if e=='EnemyLvl3' and fs==1:c=200
        elif e=='AltarGreen':
            if self.pts<1:self.failed='points';return
            c=75
        elif fly:
            if k=='E' and cnt+fs<cap:
                c=100;gain=500+50*s['FireflyFriend'];reward=75*(1+s['FireflyFriend'])
            elif k=='T' and s['EatThem'] and (fs or self.eaten<2*s['EatThem']):
                c=250
            elif k=='T' and not s['EatThem'] and cnt==2 and not fs:c=100
            elif k=='E' and fs==1 and cap==3 and cnt>=2:
                c=100;reward=75*(1+s['FireflyFriend'])
            else:self.failed='fly';return
        elif k=='T':
            if e=='EnemyLvl1' and cnt<10:
                c=100;damage=1;last=cnt==9;reward=150+15*s['RodentAffinity']
            elif e=='FenceMoldy' and not cnt:c=350;reward=200
            elif e in ('EnemyLvl2','EnemyLvl3','OldManCritter') and cnt<(2 if e=='EnemyLvl3' else 1):
                c=1000;damage=1;reward=1000+100*s['CritterAffinity'];last=e!='EnemyLvl3' or cnt==1
            elif e=='EnemyLvl4' and not cnt:
                c=7500;damage=2;rate=70/1.5;reward=7000
            elif e=='MineShaft' and cnt<3:c=300;reward=150
            else:self.failed='fight';return
        elif k=='E':
            if p==FIRE and (self.loot['tails'] or self.loot['rats']):c=200;reward=200
            elif p==SC and cnt<10:c=250;reward=200
            elif e in ('Chest01','Chest_Booze','WoodPile_Shield') and not cnt:c=150
            elif e in ('BarrelMana','WoodPile') and not cnt:c=120
            elif p==ELDER and self.loot['bat']:c=200
            else:self.failed='interact';return
        elif k=='R' and p in (GUARD,FISH,ELDER):
            c=150 if p==FISH else 1500 if p==GUARD and not self.loot['booze'] else 200
        else:self.failed='speak';return
        speed=1+.3*self.heart
        if k=='T':
            atk=(1+.5*self.body+.1*min(self.body,s['BodyControl']))*(1+self.sword)+.1*s['HandToHand']
            c/=atk
        if k=='R':c/=1+.1*s['DirtyJokes']
        c/=(1+lv/20)**.8
        ticks=ceil(c/speed)
        while self.pots and self.mana-(ticks-1)*speed<self.mx*.1:
            self.mana+=500*(1+.15*s['PotionAffinity']);self.pots-=1
        margin=self.mana-(ticks-1)*speed
        if margin<=0:
            self.failed='mana';return
        if damage:
            hits=int((self.timer+(ticks-last)*speed+1e-7)/rate)
            self.timer=(self.timer+ticks*speed)%rate
            if self.shield:
                eff=min(.9,(self.body+sum(2*.66**(0 if i<2 else 1+(i-2)//4) for i in range(self.body)))/100)
                shield=self.shield
                for _ in range(hits):
                    blocked=damage*eff if shield>0 else 0
                    shield-=blocked;self.hp-=damage-blocked
            else:self.hp-=damage*hits
            if self.hp<.001:
                self.failed='hp';return
        else:self.timer=0
        self.mana=min(self.mx-speed,self.mana-c+gain)
        if self.mana<=0:self.failed='mana';return
        self.low=min(self.low,margin)
        self.ticks+=ticks;self.spent+=c
        self.keys+=k
        if not(fly and k=='T' and not s['EatThem']):
            self.x[key]+=(self.roll() if callable(self.roll) else self.roll)*(1 if cnt else 3)/(1+lv//10/3 if k=='R' else 1)
        self.used[key]+=1
        self.add(reward)
        if dest:self.pos=dest
        elif e=='AltarGreen':
            self.pts-=1
            if k=='T':self.body+=1;self.hp=min(24+2*s['MaxHealth'],self.hp+2)
            if k=='E':self.spirit+=1;self.mx+=200+100*(s['SpiritControl']>=self.spirit)
            if k=='R':self.heart+=1
        elif fly:
            if k=='T' and s['EatThem']:
                self.eaten+=1;self.hp=min(24+2*s['MaxHealth'],self.hp+2)
        elif e=='EnemyLvl1':self.loot['rats']+=1
        elif e in ('EnemyLvl2','EnemyLvl3'):self.loot['tails']+=1
        elif e=='OldManCritter':self.loot['key']=1
        elif p==FIRE:
            if self.loot['tails']:self.loot['tails']-=1;self.tails+=1
            else:self.loot['rats']-=1;self.burns+=1
        elif e=='Chest_Booze':self.loot['booze']=1
        elif e=='Chest01':self.sword=.5
        elif e=='WoodPile':self.sword=.2
        elif e=='WoodPile_Shield':self.shield=3
        elif e=='MineShaft':self.loot['bat']+=1
        elif e=='BarrelMana':self.pots+=1
        elif p==ELDER and k=='E':self.loot['bat']-=1;self.pots+=1
        elif p==SC:self.trained+=1
        elif p==GUARD:self.talks+=1
        if self.verbose and not dest:
            print(self.pos,k,int(c),int(self.mana),round(self.hp,1),self.pts,self.xp,self.body,self.spirit,self.heart)
    def info(self):
        return dict(keys=self.keys,body=self.body,spirit=self.spirit,heart=self.heart,
                    mana=round(self.mana,1),maxmana=self.mx,hp=self.hp,xp=self.xp,points=self.pts,
                    shield=self.shield,weapon=self.sword,potions=self.pots,spent=round(self.spent,1),
                    seconds=round(self.ticks/60,2),loot=dict(self.loot),margin=round(self.low,1),
                    rat_burns=self.burns,tail_burns=self.tails,scarecrow=self.trained,talks=self.talks)


def opening(s,n,b,h,m,split=None):
    """Reach the southern fireflies after building n rats and stat points."""
    if split is None:split=2
    z=Route(s).run('WD'+'T'*split+'AAESS')
    if z.failed:return z
    if split==n:
        z.stat(b,m,h,'RTE').go('WWEEDSSSTSS')
    else:
        z.stat(min(b,1),min(m,1),min(h,max(0,z.pts-2)),'RTE')
        z.stat(b,m,h,'TER')
        z.run('WWEDD'+'T'*(n-split)+'AAESS')
        z.stat(b,m,h,'RTE').run('DSTSS')
    return z

def starters(s,n=10):
    f=level(s[RAT,'T'])
    if n<10:return [2]
    if s['HandToHand']>=6 or f>=40:return [10,2,4]
    if f>=23:return [2,3,4]
    return [2,3]

def start(s,n,b,h,m):
    opts=[]
    h=max(0,min(h,score(n*(150+15*s['RodentAffinity'])+225)-b-m))
    for i in starters(s,n):
        z=opening(s,n,b,h,m,i)
        if z.failed:continue
        z.run('EE')
        if not z.failed and z.body>=b and z.spirit>=m:opts.append(z)
    return min(opts,key=lambda q:q.ticks) if opts else None

def burn(z,n):
    """Go east via the bonfire, then come back after refilling."""
    result=None
    for k in range(min(7,n-1),-1,-1):
        y=z.copy().run('DDDDDS'+'E'*k+'DDDEEAAA'+'E'*(n-k))
        if not y.failed and y.low>=2:return y
        if y.burns and y.pos==FIRE and (result is None or result.burns<y.burns):
            result=y
    return result

def farmstart(s):
    candidates=[]
    def consider(z):
        if z and not z.failed and z.burns:candidates.append(z)
    n=level(s[RAT,'T'])
    for r in (BASE,SHORT,R5,EARLY4,SPLIT5,HEART5,HEART6,SPLIT6):
        consider(Route(s).run(r))
    if n>=10:
        for count in [10,9,8,7]:
            for b,h,m in [(1,5,2),(1,4,2),(1,3,2),(1,2,2),(1,1,3),(1,0,3),(2,1,2)]:
                y=start(s,count,b,h,m)
                if y is None:continue
                consider(burn(y,count))
                if count>=9 and y.hp>0 and y.mx>=1100:
                    for k in [6,5,4,3]:
                        z=y.copy().run('DDDDDS'+'E'*k+'DDDEWD')
                        z.stat(b=1,h=h+1,s=m+1,order='ER').run('WWEESSASEAAA'+'E'*(count-k))
                        if not z.failed:
                            consider(z)
                            break
            if candidates and max(z.burns for z in candidates)>=count:break
    if not candidates:raise ValueError("no affordable initial rat route")
    return min(candidates,key=lambda q:(q.ticks+120)/q.burns)

def replay(s,keys,delta=20):
    """Synthetic progression only. Caller owns the returned Counter."""
    z=Route(s,delta).run(keys)
    if z.failed:raise ValueError((len(z.keys),z.pos,z.failed,z.info(),keys))
    out=s.copy()
    out.update(z.x)
    for k,x in [('RodentAffinity',55*z.burns),('CritterAffinity',75*z.tails),('HandToHand',25*z.trained)]:
        if x:
            out[k,'xp']+=x
            out[k]=skilllevel(out[k,'xp'])
    if level(out[FISH,'R'])>=11 and z.used[FISH,'R']>=1:out['EatThem']=max(out['EatThem'],1)
    if level(out[ELDER,'R'])>=8 and z.used[ELDER,'R']>=1:out['PotionAffinity']=max(out['PotionAffinity'],1)
    return out,z


def train_fisher(s):
    opts=[]
    for b,h,m in [(1,4,3),(1,4,4),(2,3,4)]:
        z=start(s,10,b,h,m)
        if not z:continue
        z.run('EDDDSSSSSAAAAAAAEE').go(FISH)
        if z.failed:continue
        while z.used[FISH,'R']<40:
            v=z.copy().run('R')
            if v.failed:break
            z=v
        if z.used[FISH,'R']:opts.append(z)
    return min(opts,key=lambda q:q.ticks/(2+q.used[FISH,'R'])) if opts else None

def train_sc(s):
    opts=[]
    for b,h,m in [(4,4,3),(4,4,2),(3,5,3),(3,5,2),(2,6,2),(2,6,3),(1,6,3)]:
        z=start(s,10,b,h,m)
        if not z:continue
        z.run('WAAAAWEESSTWWE')
        if z.pts and z.heart<4 and level(s[(54,53),'C'])>2:z.run('AAAR')
        z.go((52,48),'EEE',SC)
        if z.failed:continue
        for pre in (0,1,2,3,4,5,6):
            y=z.copy().run('E'*pre).go((60,46),'EEE',SC)
            if y.failed:continue
            while y.trained<10:
                v=y.copy().run('E')
                if v.failed:break
                y=v
            if y.trained:opts.append(y)
    return min(opts,key=lambda q:(q.ticks+150)/q.trained) if opts else None

def east(s,b,h,m,wood=True,n=10,k=0,reserve=False):
    z=start(s,10,b,h,m)
    if z is None:return None
    if wood:z.run('EDDDDWWESSDDDDS')
    else:z.run('DDDDDDDDS')
    z.run(('EWDD D' if reserve else 'EEWDD D')+'T'*n+'AA')
    z.stat(99,max(m,4),h,order='ERT')
    z.run('WWEE SSAAA')
    if k:z.run('WWW'+'T'*k+'WW')
    return z

def eastfarm(s):
    opts=[]
    for b,h,m in ((4,3,3),(4,2,3),(4,3,2),(3,4,3),(3,4,2),(2,5,2),(2,5,3)):
        for wood in (True,False):
            y=east(s,b,h,m,wood)
            if not y:continue
            if y.failed:
                if y.used[(72,55),'T']:
                    z=Route(s).run(y.keys)
                    if not z.failed:opts.append(z)
                continue
            y.run('W')
            for n in (2,1):
                z=y.copy().run('WW'+'T'*n+'WW')
                if not z.failed:
                    z.run('EEE SSSSSS A')
                    while not z.failed and z.burns+z.tails<18:
                        v=z.copy().run('E')
                        if v.failed:break
                        z=v
                    if not z.failed:opts.append(z)
            z=y.copy().run('SSA')
            if not z.failed:
                while z.burns<20:
                    v=z.copy().run('E')
                    if v.failed:break
                    z=v
                opts.append(z)
    if not opts:return None
    return max(opts,key=lambda z:((8*z.tails+z.burns+.2*z.used[(72,55),'T']+.2*z.used[(67,52),'T'])/(z.ticks+150)))

def city_route(s,body=None,spirit=4,heart=2):
    opts=[]
    for b,h,m in [(4,heart,3),(4,heart,2),(3,heart,3),(2,heart,3),(5,heart,3)]:
        z=east(s,b,h,m,True,10,2)
        if not z or z.failed:continue
        z.run('E').go((70,50),'TT',MANA,'EE',(71,44),'E',(67,46))
        if z.failed:continue
        z.stat(body or 99,spirit,heart,'RET')
        if not z.failed:opts.append(z)
    return min(opts,key=lambda z:z.ticks) if opts else None
def city_prefix(a,body=None,spirit=4,heart=2):
    z=city_route(parse(a),body,spirit,heart)
    return z.info() if z else None


def decision(y,action,reason):
    if y is None or not y.keys or y.failed:
        raise ValueError('no safe '+action+' training prefix')
    out=y.info()
    out.update(phase='forest',action=action,reason=reason)
    return out

def farm(a):
    s=parse(a)
    z=eastfarm(s) if s['HandToHand']>=7 else None
    if not z:
        z=farmstart(s)
    return decision(z,'farm','Build rodent and critter XP at the campfire.')

def pilgrimage(s,h=2,m=4,west=1,booze=1,blade=0,b=4,n=2,verbose=False,reserve=True):
    z=east(s,b,h,3,True,10,2,reserve)
    if not z or z.failed:return z
    z.verbose=verbose
    z.go('E',(70,50),'TT',MANA,'E')
    if blade:
        z.go((71,44),'E',(67,46)).stat(99,m,h,'ERT').go((66,46),'E',MANA)
    z.go('E',(70,55)).stat(99,m,h,'ERT')
    if reserve:z.go(EAST,'E')
    z.go(FIRE,'E'*n,(64,58),'T',(57,60),'E')
    if booze:
        z.go((59,68),'EE',BOTTLE,'E',(59,68),'E',(57,60))
    z.go('E',(52,58),'E',(53,56),'TT',(54,53)).stat(99,m,h,'ERT')
    z.go(WEST)
    if west:
        z.go((57,55),'T',WEST)
    # With Eat Them unlocked, Fight then Interact twice leaves repeatable
    # healing on this exhausted three-firefly tile. No extra mana assumed.
    z.go('TEE')
    if west and z.pts:
        z.go((54,53)).stat(99,m,h,'ERT').go(WEST)
    if not z.failed and z.hp<24:z.go('T'*ceil((24-z.hp)/2))
    z.go(BEAST,'T',(48,48),'EEE',GUARD)
    while not z.failed and z.talks<50:
        v=z.copy().run('R')
        if v.failed:break
        z=v
    return z


def safe(s,z):
    if not z or not z.keys:return None
    if z.failed:z=Route(s).run(z.keys)
    return z if not z.failed else None

def train_west(s):
    # Re-evaluate each time, since costly legs become possible at different rolls.
    opts=[]
    for h in (6,5,4,3,2,1,0):
        for n in (4,2):
            y=pilgrimage(s,h,4,0,1,0,2 if h>=5 else 4,n)
            if not y:continue
            if y.talks:
                opts.append((10000*(y.talks+2)/(y.ticks+120),y))
                continue
            z=safe(s,y)
            if not z or z.tails<2:continue
            # Highest priority is training tiles after the crossing. A failed
            # attack gives no fight XP, so keep building tails and approach XP.
            stage=(
                7 if z.used[BEAST,'T'] else
                6 if z.used[WEST,'E']>=2 else
                5 if z.used[(53,56),'T']>=2 else
                4 if z.shield else
                3 if z.loot['booze'] else
                2 if z.used[(57,60),'E'] else
                1 if z.used[(64,58),'T'] else 0)
            opts.append((.1*stage+.018*z.tails+ .015*z.heart+.0001*len(z.keys),z))
    if not opts:return None
    return max(opts,key=lambda t:t[0])[1]

def next_route(s):
    if s['RodentAffinity']<17 or level(s[RAT,'T'])<32:
        return farmstart(s),'rats','Burn rats and reinvest experience in faster travel.'
    if not s['EatThem']:
        z=train_fisher(s)
        if z:return z,'fisher','Train the fisherman dialogue until the first healing skill unlocks.'
        return farmstart(s),'rats','Build travel familiarity before heading south.'
    if s['HandToHand']<10:
        z=train_sc(s)
        if z:return z,'scarecrow','Train Hand to Hand through the Old Man gate.'
        for h in (1,0):
            q=start(s,10,4,h,3)
            if q:
                q.run('WAAAAWEESSTWWE').go((52,48),'EEE',SC,'E')
                if q.used[(57,55),'T']:
                    return safe(s,q),'gate','Train the gate approaches to reach the scarecrow.'
        return farmstart(s),'rats','Build more rat XP and combat speed.'
    # Two nests, two double critters and a club fund the trip south.
    # Fight the western beast only when simulated HP and mana permit it.
    if s['CritterAffinity']>=13 and s['RodentAffinity']>=30:
        z=train_west(s)
        if z:
            if z.talks:
                return z,'guards','Speak to the drunk guards with wine to earn the password.'
            return z,'west','Train the path to the western beast, shield, wine and firefly healing.'
    z=eastfarm(s)
    if z:
        return z,'critters','Use both rat nests and burn critter tails before rats.'
    return farmstart(s),'rats','Prepare both eastern rat and critter fights.'

def choose(a):
    """Supply one keyboard route. Completion requires the real password flag.

    Not an achievement or progression assertion. Check a new game snapshot
    after every loop. UI interruptions and frame rates are not simulated.
    """
    if a['PlayerData'].get('HasPassword'):return None
    s=parse(a)
    z,action,why=next_route(s)
    return decision(z,action,why)
