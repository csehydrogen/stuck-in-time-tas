"""Test a pre-city weapons and combat route from synthetic checkpoints only."""
import random,time,sys
from eight_open import *
import eight_open as orig,tas_chain_test as tt
from math import floor
FISH=f.FISH
SAM=(67,66)
class Hunt(West):
    def copy(self):
        z=super().copy();z.__class__=Hunt;return z
    def step(self,k):
        p=self.pos
        if not (k=='T' and p in (ELDER,FISH,SAM,FIREBAT)):
            return super().step(k)
        assert not self.used[p,k]
        base,xp,dmg,interval={ELDER:(4000,5000,3,80/1.5),FISH:(6000,5000,3,50),SAM:(10000,7000,3,50),FIREBAT:(3000,2000,2,50)}[p]
        s=self.s
        power=(1+.5*self.body+.1*min(self.body,s['BodyControl']))*(1+self.sword)+.1*s['HandToHand']
        c=base/power/(1+level(s[p,k])/20)**.8
        speed=1+.3*self.heart
        n=ceil(c/speed)
        while self.pots and self.mana-(n-1)*speed<self.mx*.1:
            self.pots-=1;self.mana+=min(self.mx*.895,500*(1+.15*s['PotionAffinity']))
        if self.mana-(n-1)*speed<=0:self.failed='mana';return
        hits=floor((self.timer+(n-1)*speed+1e-7)/interval)
        self.timer=(self.timer+n*speed)%interval
        shield=self.shield
        eff=(self.body+sum(2*.66**(0 if i<2 else 1+(i-2)//4) for i in range(self.body)))/100
        for _ in range(hits):
            block=dmg*eff if shield>0 else 0
            shield-=block*.5;self.hp-=dmg-block
        if self.hp<.001:self.failed='hp';return
        self.add(xp);self.mana=min(self.mx-speed,self.mana-c+(3000 if p==FIREBAT else 0))
        if self.mana<=0:self.failed='mana';return
        self.keys+=k;self.spent+=c;self.ticks+=n
        self.x[p,k]+=3*(self.roll() if callable(self.roll) else self.roll)
        self.used[p,k]+=1
    def heal(self,fly,n=24):
        if self.failed:return self
        total=int(f.elements[fly][-1])
        left=total-self.used[fly,'E']-self.used[fly,'T']
        if not self.s['EatThem']:return self.go(fly,'E'*left)
        if self.hp<n and left>=2 and self.eaten<self.s['EatThem']*2:
            self.go(fly,'T'+'E'*(left-1))
            self.go('T'*max(0,ceil((n-self.hp)/2)))
        else:self.go(fly,'E'*left)
        return self
def replay(s,keys,roll=20):
    if 'AAAA' not in keys:return orig.replay(s,keys,roll)
    z=Hunt(s,roll).run(keys)
    if z.failed:raise ValueError((z.pos,z.failed,keys))
    out=s.copy();out.update(z.x)
    gains=dict(BodyControl=20*z.used[ELDER,'T']+40*z.used[FISH,'T']+100*z.used[SAM,'T'],SpiritControl=50*z.used[FIREBAT,'T'],RodentAffinity=55*z.burns,CritterAffinity=75*z.tails,HandToHand=25*z.trained)
    for k,x in gains.items():
        if x:
            out[k,'xp']+=x
            out[k]=f.skilllevel(out[k,'xp'])
    for p,skill,tiers in ((ELDER,'PotionAffinity',(8,20,35,47,56)),(FISH,'EatThem',(11,20,32,41,52))):
        if z.used[p,'R']:out[skill]=max(s[skill],sum(level(out[p,'R'])>=x for x in tiers))
    return out,z
def variants(s,loot=0):
    for b,m in [(1,2),(2,2),(2,3),(3,2),(3,3),(4,2),(4,3),(5,3)]:
        z=stream(s,b,m)
        if not z:continue
        z.__class__=Hunt
        if loot:z.run('DDDDDS'+'E'*loot+'DDD')
        else:z.run('DDDDDDDDS')
        z.run('EEWDDD'+'T'*10+'AA')
        if z.failed:continue
        for sp in (3,4,5,6,7):
            for bi in (b,b+1,b+3,99):
                y=z.copy().stat(bi,sp,99,'TER').run('WWEESSAAAWWWTTWW')
                if y.failed:continue
                yield y
def supply(s,loot=0):
    for z in sortpool(variants(s,loot)):
        for extra in (True,False):
            y=z.copy().go('E')
            if extra:
                y.go(X,'TT')
                for v in (z.copy().go('EE',X,'TT'),y):
                    t=v.copy().go(C,'E',MANA,'E'*(3-v.used[MANA,'E']),U)
                    if not t.failed:yield t
                y.go(MANA)
            y.go('EE',U)
            if y.failed:continue
            yield y
def leave(s,loot=0):
    for a in sortpool(supply(s,loot)):
        for n in (4,5,6,7):
            if n<a.spirit:continue
            q=a.copy().stat(99,n,0,'ET')
            if q.body<5:continue
            for sword in ((0,) if q.sword else (1,0)):
                b=q.copy().go(B,'E')
                if sword:b.go(C,'E')
                b.go(M,'TTT',L,'EEE',P)
                if b.failed:continue
                if b.hp<21:b.heal(P)
                else:b.go('EEE')
                if b.failed:continue
                b.go(ELDER,'EEET')
                if b.failed or b.hp<.7:continue
                yield b
def talk(s,loot=0):
    opts=[]
    left=max(1,ceil((5850-s[ELDER,'R'])*(1+level(s[ELDER,'R'])//10/3)/19))
    for y in sortpool(leave(s,loot)):
        for _ in range(left):
            q=y.copy().run('R')
            if q.failed:break
            y=q
        if y.used[ELDER,'R']:opts.append(y)
    return max(opts,key=lambda z:(z.used[ELDER,'R']+2)/(z.ticks+80),default=None)
def sample(name,num):
    s=w.parse(tt.load_checkpoint(num,name))
    z=base.potions(s)
    print('old',stats(z),z.used[ELDER,'R'])
    for n in (0,5,10):
        u=talk(s,n)
        if u:print(n,stats(u),u.used[ELDER,'R'],u.keys)
if __name__=='__main__':sample(sys.argv[1],int(sys.argv[2]))
