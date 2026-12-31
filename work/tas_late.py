"""Late-game route compiler. Uses ordinary key labels; no game writes or input.
Offline projections deliberately ignore critical hits, incidental skill gains and
most incidental combat XP. Rebuild after each actual loop boundary."""
import math, heapq, re
from collections import Counter
from pathlib import Path
import game
from functools import lru_cache
import tas_geometry as t
CH=(63,12); ALT=(54,9); QUEEN=(33,75); NEC=(88,78); KING=(63,3); FIRE=(66,56)
CRYSTALS=[(11,26),(15,26),(15,30),(11,30)]
dirs={'D':(1,0),'A':(-1,0),'W':(0,-1),'S':(0,1)}
BLOCK={'EnemyLvl4':(7500,2),'EnemyLvl5':(4000,1.5),'EnemyLvl6Hydra':(20000,2),'FenceMoldy':(350,0)}
def keystrokes(s):
    return sum(len(g)//10+len(g)%10 for g in (m[0] for m in re.finditer(r'(.)\1*',s)))
def level(x):return t.level(max(0,x))
def costfac(x):return (1+level(x)/20)**.8
def has_crystals(a):return bool(a['PlayerData'].get('EndCristal01'))
class Budget(Exception):pass
class Journey:
    def __init__(self,a,z,roll=14):
        self.a=a; self.z=z; self.roll=roll
        if not z.get('ready') or tuple(z['pos'])!=CH:raise Budget('castle approach incomplete')
        self.p=CH; self.path=[z['keys']];self.passages={'Guards','ChancelorBarrels','CastleDoor'}|set(z.get('opened',[]))
        if has_crystals(a):self.passages.add('SecretPassageMountain')
        self.defeated={tuple(p) for p in z.get('defeated',[]) if isinstance(p,(tuple,list))}; self.boots=z.get('boots',True)
        self.hp=float(z['hp']);self.m=float(z['mana']);self.time=z['seconds']
        self.b=int(z['body']); self.h=int(z['heart']); self.s=int(z['spirit']); self.xp=int(z['xp'])
        self.armor=float(z.get('shield',0));self.weapon=1+float(z.get('weapon',0))+.1*z.get('forge',0)
        self.heals=z.get('health',0);self.pots=z.get('potions',0);self.big=z.get('big',0)
        self.skill={k:int(v.get('Lvl',0)) for k,v in a['SkillsData']['Skills'].items()}
        self.research=int(a['PlayerData']['MountainMapResearch']);self.love=False;self.poison=0
        self.td={(int(v['X']),int(v['Y'])):v for v in a['TerrainData']}
        self.ed={(int(v['X']),int(v['Y'])):v for v in a['ElementData']}
        self.fam={}; self.dead=set(); self.nch=0; self.danger=0;self.time_left=0;self.stage='chancellor'
        self.checkpoints=[];self.chats=0;self.bosses=set()
        self.maxhp=24+2*self.sk('MaxHealth')
        self.fuse=False;self.book_spend=Counter();self.trips=0
        self.used=Counter()
    def sk(self,k):return self.skill.get(k,0)
    def mx(self):return 500+200*self.s+100*min(self.s,self.sk('SpiritControl'))
    def speed(self):return 1+.3*self.h
    def atk(self):return (1+self.b*.5+.1*min(self.b,self.sk('BodyControl')))*self.weapon+.1*self.sk('HandToHand')
    def available(self):return int((math.sqrt(1+4*self.xp/75)-1)/2)-self.b-self.s-self.h
    def base(self,p,key):
        return (self.ed if t.elements.get(p) else self.td).get(p,{}).get(key+'Xp',0)
    def f(self,p,k):return self.fam.get((p,k),self.base(p,k))
    def predict(self,p,k,base):
        return base*(2 if self.love else 1)/costfac(self.f(p,k))/(self.atk() if k=='F' else 1+.1*self.sk('DirtyJokes') if k=='S' else 1)
    def mark(self,phase):
        self.stage=phase
        self.checkpoints.append(dict(name=phase,at=round(self.time,3),mana=int(self.m),hp=round(self.hp,1),stats=[self.b,self.s,self.h],fights=self.nch))
    def hit(self,d):
        self.hp-=d
        if self.hp<=.00001:
            if self.heals:self.heals-=1; self.hp=10
            else:raise Budget('health')
    def drink(self):
        if self.pots:self.pots-=1;v=500
        elif self.big:self.big-=1;v=2500
        else:return
        self.m=min(self.mx(),self.m+min(v*(1+.15*self.sk('PotionAffinity')),.895*self.mx()))
    def bank(self):
        return self.m+sum(qty*min(size*(1+.15*self.sk('PotionAffinity')),.895*self.mx()) for size,qty in ((500,self.pots),(2500,self.big)))
    def act(self,ch,base,damage=0,reward=0,mana=0,rate=50):
        k={'E':'I','R':'S','T':'F'}.get(ch,'C')
        p=self.p; v=self.speed(); cost=self.predict(p,k,base); n=max(1,math.ceil(cost/v))
        while (self.pots or self.big) and n>1 and self.m-(n-1)*v<self.mx()*.1:self.drink()
        if self.m<=(n-1)*v+.01:raise Budget('mana')
        if damage:
            armor=self.armor
            eff=min(.90,(sum(3*.75**(j//5) for j in range(self.sk('DefenseEfficiency')))+self.b+sum(2*.66**(0 if j<2 else 1+(j-2)//4) for j in range(self.b)))/100)
            hits=min(n-1,math.floor((self.time_left+(n-1)*v)/rate))
            self.time_left=(self.time_left+n*v)%rate
            for _ in range(hits):
                absorbed=damage*eff if armor>0 else 0
                armor-=absorbed*(1-float(self.a['PlayerData'].get('DefenseParry',.5)))
                self.hit(damage-absorbed)
        else:self.time_left=0
        self.poison+=n*v
        if p[0]<=20 and 22<p[1]<=40:
            for _ in range(int(self.poison//600)):self.hit(1)
        self.poison%=600
        value=self.f(p,k)
        self.fam[p,k]=value+self.roll*(1 if (p,k) in self.fam else 3)/(1+level(value)//10/3 if k=='S' else 1)
        self.m=min(self.mx()-v,self.m-cost+mana+reward*self.sk('ManaKill')/50)
        if self.m<self.mx()*.1:self.drink()
        self.used[p,k]+=1
        self.time+=n/60; self.xp+=reward;self.path.append(ch)
        if self.m<=0:raise Budget('mana after action')
    def travel(self,dest):
        start=self.p
        if start==dest:return
        q=[(0,start)];dist={start:0}; prev={}
        while q:
            g,p=heapq.heappop(q)
            if dist[p]<g:continue
            if p==dest:break
            e=t.elements.get(p); need=e in BLOCK and p not in self.defeated
            walk=t.crossing(p,self.boots,self.research,need or p in self.defeated)
            if not math.isfinite(walk) or walk>=100000:continue
            w=self.predict(p,'C',walk)+(self.predict(p,'F',BLOCK[e][0]) if need else 0)
            opts=[]
            for key,(dx,dy) in dirs.items():
                u=(p[0]+dx,p[1]+dy);elem=t.elements.get(u)
                if u not in t.terrain or elem in t.permanent_walls or (elem in t.conditional_walls and elem not in self.passages):continue
                if not elem and not math.isfinite(t.terrain_costs[t.terrain[u]]):continue
                opts.append((key,u,w))
            if p in ((65,45),(72,28)) and level(self.f((72,28),'I'))>=20:
                opts.append(('E',(72,28) if p==(65,45) else (65,45),self.predict(p,'I',800 if p==(65,45) else 800)))
            for k,u,cost in opts:
                d=g+math.ceil(cost/self.speed())+1.2
                if d>=dist.get(u,math.inf):continue
                dist[u]=d;prev[u]=(p,k);heapq.heappush(q,(d,u))
        if dest not in prev:raise Budget('no open path to '+str(dest))
        steps=[];p=dest
        while p!=start:
            prevp,key=prev[p];steps.append((key,p));p=prevp
        for k,u in steps[::-1]:
            p=self.p; e=t.elements.get(p)
            if e in BLOCK and p not in self.defeated:
                self.act('T',*BLOCK[e]);self.defeated.add(p)
            self.act(k,(800 if p==(65,45) else 800) if k=='E' else t.crossing(p,self.boots,self.research,p in self.defeated))
            self.p=u
    def point(self,c):
        if self.available()<=0:raise Budget('no points')
        self.act(c,75)
        if c=='T':self.b+=1;self.hp=min(self.maxhp,self.hp+2)
        elif c=='R':self.h+=1
        else:self.s+=1
    def ch(self):
        self.act('T',20000,3,9000);self.nch+=1
    def grow(self,body,heart,spirit):
        self.mark('Chancellor')
        for trip in range(55):
            if self.b>=body and self.s>=spirit and self.h>=heart:break
            if self.p!=CH:raise Budget('lost route')
            while self.hp>5 or self.heals:
                if self.available()>=max(12, min(140,body+heart+spirit-self.s-self.b-self.h)):break
                if self.bank() < self.predict(CH,'F',20000)+75:break
                self.ch()
                if self.nch>15500:raise Budget('farming cap')
            if self.available()<1:raise Budget('castle needs training')
            budget=self.bank()
            self.travel(ALT)
            trip_cost=max(100,budget-self.bank())
            while self.available()>0:
                if self.hp<8:key='T'
                elif self.s<min(12,spirit) and self.mx()<3000:key='E'
                elif self.hp<self.maxhp-2:key='T'
                elif self.s<min(15,spirit) and self.b>=55:key='E'
                elif self.b<80:key='T'
                elif self.h<min(heart,int(self.b*.44)):key='R'
                elif self.b<body:key='T'
                elif self.h<heart:key='R'
                elif self.s<spirit:key='E'
                else:break
                reserve=trip_cost+min(450,self.predict(CH,'F',20000))+40
                if self.bank()<reserve+self.predict(ALT,{'T':'F','E':'I','R':'S'}[key],75):
                    if self.available() and self.b+self.s+self.h==self.z['body']+self.z['spirit']+self.z['heart']:
                        # Even a partial trip improves both the approach and altar.
                        self.point(key)
                    break
                self.point(key)
            self.travel(CH)
            self.trips+=1
            for _ in range(480):
                if self.m>5000 and (self.b<body or self.s<spirit or self.h<heart):break
                if self.m>self.mx()*.985 or self.hp<6:break
                if self.predict(CH,'F',20000)>180*self.sk('ManaKill')-4:break
                self.ch()
        if self.s<spirit or self.b<body or self.h<heart:raise Budget('training stage incomplete')
        self.mark('Equipped')
    def recharge(self):
        self.travel(QUEEN)
        for _ in range(35):
            if self.m>self.mx()*.98 and QUEEN in self.bosses:return
            self.act('T',30000,2,5000,15000)
            self.bosses.add(QUEEN)
        if self.m<self.mx()*.85:raise Budget('queen reserve')
    def train_speech(self):
        self.mark('Necromancer')
        # Return through the sewer. In an early world the path to the queen
        # costs much more than the castle passage.
        for _ in range(44):
            prev=self.m
            self.travel(NEC)
            reserve=max(5500,(prev-self.m)*1.12+1200)
            start=self.chats
            while level(self.f(NEC,'S'))<70 and self.m>reserve:
                self.act('R',300);self.chats+=1
            if level(self.f(NEC,'S'))>=70 or self.chats==start:break
            self.travel(CH)
            self.refill()
        if self.chats==0:raise Budget('insufficient conversation budget')
    def refill(self):
        if self.p!=CH:raise Budget('no castle refill')
        for _ in range(1400):
            if self.m>=self.mx()*.985:return
            if self.hp<5 or self.predict(CH,'F',20000)>180*self.sk('ManaKill')-4:raise Budget('castle refill')
            self.ch()
        raise Budget('insufficient castle refill')
    def maps(self,goal):
        self.mark('Mountain maps')
        shelves={p:100-int(self.ed[p]['Xtra']) for p,e in t.elements.items() if e=='CastleMaps'}
        while self.research<goal and shelves:
            p=min(shelves,key=lambda v:abs(v[0]-self.p[0])+abs(v[1]-self.p[1]))
            n=min(shelves.pop(p),goal-self.research)
            if n<=0:continue
            self.travel(p)
            for _ in range(n):
                if self.m<4500:
                    self.travel(CH)
                    while self.m<self.mx()*.98:
                        if self.hp<5 or self.predict(CH,'F',20000)>180*self.sk('ManaKill')-4:raise Budget('map refill')
                        self.ch()
                    self.travel(p)
                self.act('E',200);self.research+=1;self.book_spend[p]+=1
        self.travel(CH)
        self.refill()
        self.mark('Maps complete')
    def crystals(self):
        self.mark('Blood')
        self.travel((58,31))
        for c,d in zip((7000,13000,30000,45000),(.5,1,1.5,2.5)):self.act('T',c,d,rate=46.66)
        self.bosses.add(self.p)
        self.travel((67,66));self.act('T',10000,3);self.bosses.add(self.p)
        self.travel(NEC);self.act('T',35000,3);self.bosses.add(NEC)
        self.recharge()
        self.travel((14,54))
        while self.available() and self.hp<self.maxhp-1:self.point('T')
        if not {QUEEN,NEC,(58,31),(67,66)}<=self.bosses:raise Budget('missing blood')
        self.mark('Crystals')
        for target in [(11,30),(11,26),(15,26),(15,30)]:
            self.travel(target);self.act('T',600000)
        self.passages.add('SecretPassageMountain');self.fuse=True
    def finish(self):
        if not (self.fuse or has_crystals(self.a)):raise Budget('missing crystals')
        if level(self.base(NEC,'S'))<70:raise Budget('missing conversation')
        self.mark('Time slug')
        if not self.fuse:self.refill()
        for target,c in [((14,28),350),((45,10),300),((47,7),200),(CH,2500)]:
            self.travel(target);self.act('E',c)
            if target==(47,7):self.passages.update(('SecretPassageLeft','SecretPassageRight'))
        self.passages.add('KingDoor')
        self.mark('Found Love')
        # Recharge before love makes everything twice as expensive.
        self.refill()
        if self.hp<self.maxhp-1 and self.available()>0:
            self.travel(ALT)
            while self.available()>0 and self.hp<self.maxhp-1:self.point('T')
        self.travel((55,66));self.act('E',150)
        self.travel(NEC);self.act('R',300);self.love=True;self.passages.add('KingDemon')
        self.mark('King')
        self.travel(KING);self.act('T',100000,3,rate=53.33);self.defeated.add(KING)
        self.mark('Bonfire')
        self.travel(FIRE); self.act('E',5000)
        self.mark('Ending 3')
    def result(self,goal,why,final=False):
        keys=''.join(self.path)
        return dict(phase='ending' if final else 'castle',action=goal,reason=why,seconds=round(self.time,2),keys=keys,final=final,
           stats=[self.b,self.s,self.h],hp=round(self.hp,1),mana=round(self.m),chancellor=self.nch,chats=self.chats,
           checkpoints=self.checkpoints, input_taps=keystrokes(keys), predicted=True)
def choose(a,pre=None,diagnostic=False):
    if pre is None:
        from tas_city import castle_prefix
        pre=castle_prefix(a)
    if not pre.get('ready'):raise Budget('city prefix not ready')
    train=level(next(v['SXp'] for v in a['ElementData'] if (v['X'],v['Y'])==NEC))<70
    candidates=[];partial=[]; errors=[];practice=[]
    def record(j,*args):
        out=j.result(*args)
        if diagnostic:out['_projection']=j
        return out
    if train:targets=[(160,95,260),(190,130,420),(240,170,620),(186,205,570)]
    elif has_crystals(a):targets=[(250,140,480),(330,150,520),(410,170,610),(475,185,745)]
    else:targets=[(190,100,390),(235,125,570),(330,155,610),(390,165,740)]
    for b,h,s in targets:
        j=Journey(a,pre)
        try:
            j.grow(b,h,s)
            if train:
                j.train_speech()
                candidates.append(record(j,'Train speech','Verify Necromancer level 70 at next save'))
            elif not has_crystals(a):
                # The necromancer must be alive for the wine dialogue. Confirm
                # the portal in the next real snapshot before the final attempt.
                if j.research<1800:j.maps(1800)
                j.crystals()
                candidates.append(record(j,'Four crystals','Verify the permanent portal flag next loop'))
            else:
                j.finish()
                candidates.append(record(j,'Ending 3','Slug, amulet, lever, key, wine, love, king, bonfire',True))
        except Budget as err:
            errors.append(str(err))
            if train and j.chats:partial.append(record(j,'Speech practice','Bank partial conversation XP'))
            if not train and j.research>a['PlayerData']['MountainMapResearch']:
                partial.append(record(j,'Mountain practice','Replan after books and approach'))
            elif j.nch and len(j.path)>j.nch+1:
                practice.append(record(j,'Altar practice','Train return path and permanent skills, then retry. '+str(err)))
            if j.stage=='Chancellor' and not j.trips:break
    if candidates:
        safe=[v for v in candidates if v['hp']>=3 and v['mana']>850]
        if safe:candidates=safe
        return min(candidates,key=lambda v:(v['seconds']+.033*v['input_taps'])/(max(v['chats'],1) if train else 1))
    if partial:return min(partial,key=lambda v:(v['seconds']+.033*v['input_taps'])/max(1,v['chats']))
    if practice:return max(practice,key=lambda v:(v['chancellor']+len(v['keys'])/40)/(v['seconds']+.033*v['input_taps']))
    # Train safe rounds only. No claims of progress if no enemy was killed.
    j=Journey(a,pre)
    try:
        for _ in range(100):
            if j.hp<5 and not j.heals:break
            if j.bank()<j.predict(CH,'F',20000)+25:break
            j.ch()
    except Budget:pass
    if j.nch:return record(j,'Castle practice',', '.join(errors)[:145])
    raise Budget('Chancellor cannot sustain a first fight: '+','.join(errors))
