"""Western energy and guard dialogue for simulated early routes."""
from return_guard import *
import sub_forest as base, tas_forest as f
from math import floor
FIREBAT=(36,48)
plain=f.parse
def parse(a):
    s=plain(a)
    for row in a['ElementData']:
        if (row['X'],row['Y'])==FIREBAT:
            for k,attr in [('T','FXp'),('C','CXp')]:s[FIREBAT,k]=row.get(attr,0)
            break
    return s

class West(Trial):
    def copy(self):
        z=super().copy();z.__class__=West;return z
    def step(self,k):
        if not (self.pos==FIREBAT and k=='T'):return super().step(k)
        assert not self.used[FIREBAT,k]
        skill=level(self.s[FIREBAT,k])
        speed=1+self.heart*.3
        atk=(1+self.body*.5)*(1+self.sword)+.1*self.s['HandToHand']
        cost=3000/atk/(1+skill/20)**.8
        ticks=ceil(cost/speed)
        while self.pots and self.mana-(ticks-1)*speed<self.mx*.1:self.mana+=500*(1+.15*self.s['PotionAffinity']);self.pots-=1
        if self.mana-(ticks-1)*speed<=0:self.failed='mana';return
        hits=floor((self.timer+(ticks-1)*speed+1e-7)/50)
        self.timer=(self.timer+ticks*speed)%50
        eff=(self.body+sum(2*.66**(0 if i<2 else 1+(i-2)//4) for i in range(self.body)))/100
        sh=self.shield
        for _ in range(hits):
            blocked=2*eff if sh>0 else 0
            self.hp-=2-blocked;sh-=blocked*.5
        if self.hp<.001:self.failed='hp';return
        self.spent+=cost;self.mana=min(self.mx-speed,self.mana-cost+3000)
        self.ticks+=ticks;self.keys+=k
        self.x[FIREBAT,k]+=3*(self.roll() if callable(self.roll) else self.roll)
        self.used[FIREBAT,k]+=1
        self.add(2000)
def replay(s,keys,roll=20):
    if 'SAAAAATDDDDDW' not in keys:return base.replay(s,keys,roll)
    z=West(s,roll).run(keys)
    assert not z.failed and z.used[FIREBAT,'T']
    out=s.copy();out.update(z.x)
    out['SpiritControl','xp']+=50
    return out,z
def pursue(s):
    best=[]
    for b,m0 in [(4,3),(3,2),(4,2),(3,3)]:
        x=stream(s,b,m0)
        if not x:continue
        a=West(s).run(x.keys.rstrip('E'))
        t=a.copy().go('E',(57,55),'T',SOUTH,'EE')
        if t.failed:t=a.go('EE',(57,55),'T',SOUTH,'E')
        t.run('DDDDWWESSDDDDS EEWDDD'+'T'*10+'AA')
        if t.failed:continue
        for h in range(8,1,-1):
            for m in [4,5,6,7]:
                z=t.copy().stat(99,m,h,'ERT').run('WWEESSAAAWWWTTWW')
                z.go('E',(70,50),'TT',MANA,'EE',(67,46))
                if z.failed:continue
                for m2 in set((m,7)):
                    q=z.copy().stat(99,m2,h,'ERT').go((66,46),'E',(71,44),'E',(65,45),'TTT',(60,46),'EEE',(52,48),'E',ELDER,'EEE',(52,48),'EE')
                    if q.failed:continue
                    q.go((53,56),'TT',(52,58),'E',(57,60),'E',(59,68),'EE',BOTTLE,'E',(59,68),'E',(57,60),'E')
                    q.go((54,53)).stat(99,m2,h,'ERT').go(WEST,'TEE')
                    if not q.failed and q.hp<24:q.go('T'*ceil((24-q.hp)/2))
                    q.go(BEAST,'T',(48,48),'EEE',GUARD)
                    if q.failed or q.hp<1:continue
                    while True:
                        u=q.copy().run('R')
                        if u.failed:break
                        q=u
                    if q.talks:best.append(q)
                    if q.hp<3:continue
                    for remove in (1,2,3,4,5,6):
                        if remove>q.talks:break
                        y=West(s).run(q.keys[:-remove]).run('SAAAAATDDDDDW')
                        if y.failed or y.hp<.5:continue
                        while True:
                            w=y.copy().run('R')
                            if w.failed:break
                            y=w
                        if y.talks:best.append(y)
                        break
    return max(best,key=rank,default=None)
def rank(z):
    return (z.talks+2+2*(z.used[FIREBAT,'T']>0))/(z.ticks+100)
class Planner:
    replay=staticmethod(replay)
    def __init__(self,prev):self.prev=prev
    def pick_late(self,s,rod,crit,hth):
        z,name=self.prev.pick_late(s,rod,crit,hth)
        if name=='guards':
            y=pursue(s)
            if y and rank(y)>rank(z):return y,name
        return z,name
