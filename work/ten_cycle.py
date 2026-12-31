"""Use a western Fire Bat on the way back to preserve the mana potion reserve."""
import ten_royal as r
from ten_royal import *
FIREBAT=(36,48)
FISH=(59,59)
W=(57,55)
class Round(Route):
    def copy(self):
        t=super().copy();t.__class__=Round;return t
    def step(self,key):
        p=self.pos
        if p not in [FIREBAT,FISH,W] or key!='T':return super().step(key)
        name=c.tr.elements[p]
        old=c.MOBS.get(name)
        c.MOBS[name]={FIREBAT:(3000,2000,2,50,'',1),FISH:(6000,5000,3,50,'',1),W:(1000,1000,1,50,'Critter',1)}[p]
        try:super().step(key)
        finally:
            if old is None:del c.MOBS[name]
            else:c.MOBS[name]=old
        if not self.failed:
            if p==FIREBAT:
                self.mana=min(self.mx-1-.3*self.heart,self.mana+3000)
                self.burned['SpiritControl']+=50
            if p==W:self.opened.add('OldManGate')
            if p==FISH:
                self.gold+=20
                self.burned['BodyControl']+=40
def lap(y,bat=1,fish=0,sam=0,det=0):
    z=y.copy();z.__class__=Round
    z.go((67,50))
    z.go('E'*max(0,min(3-z.used[(67,50),'E'],ceil((z.mx-z.mana+120)/455))))
    z.go((53,56),'TT',(54,53)).stats(b=99)
    z.go((51,52),'T',(48,48),'EEE',(42,54),'TT',(44,54),'E',(43,54),'E',(40,53)).stats(b=99)
    if z.failed:return
    z.go((31,56),'E',(30,54),'T'*10)
    for p in ((31,57),(34,57)):
        z.go(p,'E'*min(3,ceil((z.mx-z.mana+120)/455)))
    if bat:
        z.go((32,47),'T',(28,48),'T',FIREBAT,'T')
    z.go((40,53)).stats(b=99)
    z.go((57,53),'EEE',(54,53))
    if fish:z.go(W,'T',FISH,'T',(57,60),'EE')
    if sam:z.go((59,68),'EEE',(67,66),'T')
    if det:z.go((64,58),'T')
    z.go((61,55),'E'*(3-z.used[(61,55),'E']),(69,56),'E'*(2-z.used[(69,56),'E']),(70,53),'E'*(2-z.used[(70,53),'E']))
    if z.failed:return
    z.go((79,52),'E',(80,56),'E',(82,56),'T',(86,58),'TT',(91,59),'T',(94,59))
    z.stats(b=99).go((96,57),'T',(96,55),'EE',(97,56),'EE',(94,55),'TEE')
    if z.failed:return
    z.go('T'*max(0,ceil((24+2*z.s['MaxHealth']-z.hp)/2)),(79,52),'EE')
    z.go((67,50),'E'*(3-z.used[(67,50),'E']),MINE,'E',PRIEST,'T',PAWN,'E')
    if not z.failed:return z

def attempts(v):
    for a in options(v):
        if a.heart>1 or a.hp<3 or a.bank()<1950:continue
        for s in (7,8,6,9,10):
            z=enter(a,s,0,0)
            if not z:continue
            for opt in [(1,1,0,1),(1,0,0,0),(0,1,0,1),(1,1,1,1),(0,0,0,0)]:
                y=lap(z,*opt)
                if not y:continue
                for l,k in [(1,5),(2,5),(0,5),(1,4),(2,4),(1,3)]:
                    q=equip(y,2,l,k)
                    if not q or q.bank()<1000:continue
                    yield opt,q
def trial(i,label,steps):
    import ten_run
    ten_run.setup(**ten_run.DEFAULTS)
    v=fc.view(sim.load_checkpoint(i,label))
    for k in range(steps+1):
        best=[]
        for opt,q in attempts(v):
            w=ascend(q,65,True)
            best.append((opt,q,w))
        for opt,q,w in sorted(best,key=lambda t:(-t[2].body,-t[2].hp))[:4]:
            print(k,v.lv(CH,'T'),opt,stat(q),stat(w),flush=True)
        if best and max(w.body for _,_,w in best)>=65:break
        z,_=practice(v);sim.city_xp(v.a,v.rows,z,20,True);v=fc.view(v.a)
if __name__=='__main__':
    import sys
    trial(int(sys.argv[2]),sys.argv[1],int(sys.argv[3]))
