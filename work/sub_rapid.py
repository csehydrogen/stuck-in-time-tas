"""Candidate two-nest paths for the 1x simulation."""
import sub_forest as sub
from sub_forest import f,rf,Trial,east_sc
from math import ceil
SAM=(67,66)
class Med(Trial):
    def copy(self):
        z=super().copy();z.__class__=Med;return z
    def step(self,k):
        if self.pos!=SAM or k!='R':return super().step(k)
        lv=f.level(self.s[SAM,'R']+self.x[SAM,'R'])
        cost=200/(1+lv/20)**.8
        if self.mana<=cost+2:self.failed='mana';return
        self.keys+=k;self.mana-=cost;self.timer=0;self.spent+=cost
        self.ticks+=ceil(cost/(1+self.heart*.3))
        self.x[SAM,'R']+=(self.roll() if callable(self.roll) else self.roll)*(1 if self.used[SAM,'R'] else 3)/(1+lv//10/3)
        self.used[SAM,'R']+=1

def medicine(s):
    best=[]
    for b,m in ((1,3),(2,3),(2,4),(1,4),(2,5),(1,5)):
        z=rf.stream(s,b,m)
        if not z:continue
        z=Med(s).run(z.keys).go((57,60),'EE',(57,59)).stat(0,m,99,'R').go((59,68),'EEE',SAM)
        if z.failed:continue
        while True:
            q=z.copy().run('R')
            if q.failed:break
            z=q
        if z.used[SAM,'R']:best.append(z)
    return max(best,key=lambda x:(x.used[SAM,'R']+2)/(x.ticks+80),default=None)

def replay(s,keys,roll=20):
    if 'WDDDDDDDDWR' in keys:
        z=Med(s,roll).run(keys)
        assert not z.failed and z.used[SAM,'R']
        out=s.copy();out.update(z.x)
        out['Medicine']=sum(f.level(out[SAM,'R'])>=x for x in [10,19,31,42,54])
        return out,z
    return sub.replay(s,keys,roll)

def route(s,weight=1.2):
    rod=s['RodentAffinity'];opts=[]
    base=Trial(s).run('WD'+'T'*10+'AAESS')
    if base.failed:return
    for m,b in ((1,1),(1,2),(2,0),(2,1),(2,2),(2,3),(3,2),(3,3),(3,4)):
        if b+m>base.pts:continue
        z=base.copy().stat(b,m,base.pts-b-m,'RET')
        for path in ('DSTSS','WWEDSSSTSS'):
            y=z.copy().run(path)
            if y.failed:continue
            while y.mana<y.mx-110 and y.used[f.SOUTH,'E']<3 and not y.failed:y.run('E')
            break
        y.run('DDDDDS')
        if y.failed:continue
        for burn in ((0,4,7,10) if rod<35 else (0,7,10)):
            r=y.copy().run('E'*burn+'DDD')
            if r.failed:continue
            if r.mana<620:r.run('E')
            if r.mana<365:r.run('E')
            r.run('WDDD'+'T'*10+'AA')
            if r.failed:continue
            for add in ([0,1,2] if rod<36 else (0,1)):
                for sp in ((m,3,4) if m<3 else (3,4)):
                    a=r.copy().stat(b+add,sp,99,'TER')
                    if a.failed:continue
                    q=a.copy().run('WWEESS')
                    if q.failed:continue
                    if rod<40 or weight<1:
                        for u in (a,q):
                            t=u.copy().run('AS')
                            if t.failed:continue
                            if t.mana<t.mx-220 and t.used[f.EAST,'E']<2:t.run('E')
                            o=sub.consume(t.run('AAA'))
                            if o and not o.failed and o.burns>burn:opts.append(o)
                    if weight>0:
                        if a.mana<500:a=q
                        x=a.run('AAAWWWTTWW')
                        if x.failed:continue
                        while x.mana<x.mx-115 and x.used[f.MANA,'E']<3 and not x.failed:x.run('E')
                        o=sub.consume(x.run('SSSSSSA'))
                        if o and not o.failed and o.tails:opts.append(o)
    return max(opts,key=lambda z:(z.burns+weight*z.tails)/(z.ticks+90),default=None)

class Planner:
    replay=staticmethod(replay)
    def __init__(self,first=8,med=0,weight=1.25,start=21,critstart=30):
        self.first=first;self.med=med;self.weight=weight;self.start=start;self.critstart=critstart
    def pick_late(self,s,rod,crit,hth):
        r=s['RodentAffinity']
        if r<self.start:return sub.early(s),'rats'
        if s['HandToHand']<min(hth,self.first) or r>=self.critstart and s['HandToHand']<hth:
            z=east_sc(s)
            if z:return z,'scarecrow'
            return sub.early(s),'rats'
        if s['Medicine']<self.med and not s['EatThem']:
            z=medicine(s)
            if z:return z,'med'
        if r<rod and (r<46 or s['EatThem']):
            x=route(s,self.weight if r>=self.critstart else .1)
            if x:return x,'critters'
        return sub.pick_late(s,rod,crit,hth)
if __name__=='__main__':
    import random,sys
    import tas_chain_test as tt
    k,med,start,target=map(int,sys.argv[1:5])
    p=Planner(k,med,float(sys.argv[5]),start,target)
    a,rows=tt.initial();s=f.parse(a)
    rand=random.Random(124)
    roll=lambda:round(rand.uniform(14,26))
    t=57.575
    prev=''
    for i in range(860):
        z,l=p.pick_late(s,56,21,8)
        s,z=p.replay(s,z.keys,roll)
        t+=z.ticks/60+.15
        if not i%50 or l!=prev:print(i+1,l,round(t),s['RodentAffinity'],s['CritterAffinity'],s['Medicine'],s['HandToHand'],z.heart,z.burns,z.tails,flush=True)
        prev=l
        if l=='elder':break
