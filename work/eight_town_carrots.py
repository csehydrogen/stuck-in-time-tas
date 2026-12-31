from eight_town import *
import eight_town as ob
class Farm(Full):
    def copy(self):
        z=super().copy();z.__class__=Farm;return z
    def step(self,k):
        p=self.pos
        if k!='E' or c.tr.elements[p]!='Carrots':
            super().step(k)
            if not self.failed and p==PAWN and k=='E':
                self.gold+=self.loot['carrots']*2
                self.loot['carrots']=0
            return
        assert not self.used[p,k]
        lv=self.lv(p,k)
        speed=1+.3*self.heart
        cost=300/(1+lv/20)**.8
        self.keys+=k
        ticks=ceil(cost/speed)
        while (self.pots or self.big) and ticks>1 and self.mana-(ticks-1)*speed<=self.mx*.1:
            self.drink()
        if self.mana-(ticks-1)*speed<=0:
            self.failed='mana'
            self.ticks+=max(1,ceil(self.mana/speed))
            return
        self.timer=0
        self.mana=min(self.mx-speed,self.mana-cost)
        self.spent+=cost
        self.ticks+=ticks
        self.low=min(self.low,self.mana)
        self.x[p,k]+=42
        self.used[p,k]+=1
        self.pts+=f.score(self.xp+150)-f.score(self.xp)
        self.xp+=150
        self.loot['carrots']+=1
        if self.mana<=self.mx*.1:self.drink();self.mana=min(self.mx,self.mana)
        if self.mana<=0:self.failed='mana'
def townstart(v):
    pool=better(ob.westloop(v),lambda z:((z.heart,z.spirit,z.body,z.loot['tails']),z.bank()+z.hp*75-z.ticks*.1,z))
    for y in pool:
        y.__class__=Farm
        y.go(WESTFLY,'EEE')
        if y.failed:continue
        for fish in (1,0):
            z=y.copy()
            if fish:z.go(FISH,'T',(57,60),'TE')
            z.go(ELDER,'T')
            if z.failed:continue
            worth=15*(z.loot['hats']+4)+z.loot['tails']+z.gold
            if worth<98:continue
            n=ceil(((126 if fish else 102)-worth)/2)
            for p in [(57,47),(57,46),(58,46),(59,46),(59,47)][:n]:
                z.go(p,'E')
            z.go(FLY,'EE',MINE,'E')
            if not z.failed:yield z
def install(i=16):
    start=ob.townstart
    def plots(v):
        yield from townstart(v)
        if i&1:yield from start(v)
    ob.townstart=plots
    ob.install(1)
