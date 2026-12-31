"""Complete several goals per trip from the east altar. Runs in memory only."""
from neo_trade import *
import eight_head as head
import eight_open as opening
from sub_forest import consume
import ten_mine,fast_city as fc
import tas_city as c
def before(s,west=False):
    for b,m in ((1,2),(2,2),(3,2),(3,3),(4,3),(5,3),(4,2),(2,3)):
        t=stream(s,b,m)
        if not t:continue
        q=Hunt(s).run(t.keys.rstrip('E'))
        if west:
            q.run('EEAAAATDDDDE')
            if q.failed:q=Hunt(s).run(t.keys.rstrip('E')+'EAAAATDDDDEE')
        else:q=t;q.__class__=Hunt
        if q.failed:continue
        q.run('DDDDDS')
        for n in (10,5):
            z=q.copy().run('E'*n+'DDDEEWD')
            if z.failed:continue
            for b1 in ([b,b+2] if b<3 else [b]):
                u=z.copy().stat(b1,0,99,'TR').run('DD'+'T'*10+'AA')
                if not u.failed:yield u
def middle(s,west=False):
    for z in sortpool(before(s,west)):
        for m in (3,4,5,6) if not west else (4,5,6):
            for b in ((4,6,99) if not west else (99,)):
                a=z.copy().stat(b,m,99,'ETR')
                if a.failed or a.spirit<m:continue
                y=a.copy().run('ASAAA'+'E'*a.loot['rats'])
                if not y.failed:
                    y.go((70,53),'EE',(70,55)).stat(99)
                    if not y.failed:yield y
                if z.burns==10:yield a.run('WWEESS')
def onward(s,west=False):
    groups=sortpool(middle(s,west),key=lambda z:(z.body,z.spirit,z.heart,z.pts,z.burns))
    for q in groups:
        if q.mana<300:continue
        a=q.copy().go('AAAWWWTTWW')
        if a.failed:continue
        for extra in ([1,0] if not west else [1]):
            z=a.copy()
            if extra:
                if z.mana<max(460,740-32*z.body):z.go('E')
                z.go('DDDTTAAA')
            if z.failed:continue
            left=3-z.used[MANA,'E']
            if z.loot['tails']:
                w=z.copy()
                lim=1 if z.mana<500 and left>1 else 0
                w.go('E'*lim+'SSSSSSA'+'E'*w.loot['tails']+'DWWWWWW')
                w.go('E'*(left-lim)+'WWWW')
                if not w.failed:yield w
            z.go('E'*left+'WWWW')
            if not z.failed:yield z
def rank(xs,west=0):
    best={}
    for z in xs:
        if z.failed:continue
        sig=z.heart,z.spirit,z.body,z.pts
        k=z.hp*45+z.mana+z.pots*560-z.ticks*.45+22*z.burns+60*z.tails
        if sig not in best or k>best[sig][0]:best[sig]=k,z
    return [v for _,v in best.values()]
def elder(s,cost=1):
    old=base.potions(s) or base.potion(s)
    if not old:return
    left=max(1,ceil((5850-s[ELDER,'R'])*(1+level(s[ELDER,'R'])//10/3)/19))
    def grade(z):
        t=min(left,z.used[ELDER,'R'])+2
        benefit=(.52*z.burns+1.6*z.tails)*60*cost
        return t/max(420,z.ticks+50-benefit)
    actors=[old]
    for z in rank(onward(s)):
        if z.heart<3:continue
        for m in (5,6,7,8):
            if z.spirit>m:continue
            a=z.copy().stat(0,m,99,'ER').go(B,'E',M,'TTT',L,'EEE',P,'EEE',ELDER,'EEE')
            if a.failed:continue
            actors.append(a)
    candidates=sortpool(actors,lambda z:(z.heart,z.spirit,z.burns,z.tails))
    out=[old]
    for a in candidates:
        if a is old:continue
        for i in range(left):
            t=a.copy().go('R')
            if t.failed:break
            a=t
        if a.used[ELDER,'R']>0:out.append(a)
    return max(out,key=grade)
def westpre(s):
    for z in rank(onward(s,True)):
        if z.body<4:continue
        for m in (max(4,z.spirit),max(6,z.spirit)):
            a=z.copy().stat(99,m,0,'ET').go(B,'E',C,'E',M,'TTT',L,'EEE',P,'E',ELDER,'EEE',P,'EE')
            if not a.failed:yield a
    for z in opening.step4(s):
        z.__class__=Hunt
        yield z
def west_candidates(s):
    for q in rank(westpre(s)):
        z=q.copy().go(D,'TT',H,'E')
        if z.failed:continue
        a=max(tw.pickup(z),key=lambda r:r.mana+650*r.pots,default=None)
        if a is None:continue
        a.go(Q)
        if a.failed:continue
        for pace in (a.heart,min(a.body+a.pts+a.heart-13,a.heart+3)):
            if pace<a.heart:continue
            b=a.copy().stat(99,0,pace,'RT').heal(WEST).go(BEAST,'T',REV)
            if not b.failed:yield b
class Blend(opening.Planner):
    replay=staticmethod(replay)
    def __init__(self,rate,mode,when=32):
        self.prev=head.Planner(when=when)
        self.rate=rate
        self.mode=mode
    def pick_late(self,s,rod,crit,hth):
        if not s['EatThem'] or s['RodentAffinity']<rod or s['CritterAffinity']<crit or s['HandToHand']<hth:
            return self.prev.pick_late(s,rod,crit,hth)
        if s['PotionAffinity']<2:
            z=elder(s,self.rate)
            if z:return z,'elder'
        if self.mode:
            former=opening.pool
            try:
                opening.pool=west_candidates
                z=opening.route(s)
            finally:opening.pool=former
            if z:return z,'guards'
        return super().pick_late(s,rod,crit,hth)
def trial(label,num,rate=1,mode=1):
    a=tt.load_checkpoint(num,label)
    s=w.parse(a);rng=random.Random(124);total=0;timer=time.perf_counter()
    controller=Blend(rate,mode)
    for i in range(75):
        g=level(s[GUARD,'R'])
        z,name=controller.pick_late(s,s['RodentAffinity'],s['CritterAffinity'],s['HandToHand'])
        s,z=controller.replay(s,z.keys,lambda:round(rng.uniform(14,26)))
        s['SpiritControl','xp']+=tt.ff_xp(z)
        s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
        if g>=15 and z.talks:s['RodentCape']=1
        total+=z.ticks/60
        print(i,name,z.burns,z.tails,z.used[ELDER,'R'],z.talks,z.heart,round(total,2),report(s)[:7],round(time.perf_counter()-timer,1),flush=True)
        if g>=20 and z.talks and z.loot['booze']:break
if __name__=='__main__':trial(sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]))
