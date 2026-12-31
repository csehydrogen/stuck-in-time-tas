"""Forest routes for a post-password character. Use city combat mana refunds."""
from rapid_castle import Route as Base
import tas_forest as f
from math import ceil

class Route(Base):
    def copy(self):
        z=super().copy()
        z.__class__=Route
        return z
    def step(self,k):
        rat=(k=='E' and self.pos==f.FIRE and not self.loot['tails'] and self.loot['rats']>0)
        if rat:self.loot['tails']=1
        super().step(k)
        if rat and not self.failed:
            self.burned['CritterAffinity']-=75
            self.burned['RodentAffinity']+=55
            self.loot['rats']-=1
        if rat:self.loot['tails']=0

def consume(z):
    if z.failed or z.pos!=f.FIRE:return
    y=z.copy().go('E'*int(z.loot['tails']+z.loot['rats']))
    if not y.failed:return y
    n=y.used[f.FIRE,'E']-z.used[f.FIRE,'E']
    if n>0:
        if y.mana<=0:n-=1
        return z.copy().go('E'*n)

def farm(v,rod=56,crit=21):
    s=v.s
    needR=max(0,ceil((f.skillxp(rod)-s['RodentAffinity','xp'])/55))
    needC=max(0,ceil((f.skillxp(crit)-s['CritterAffinity','xp'])/75))
    a=Route(v).go('WD'+'T'*10+'AASS')
    plans=[]
    for b,m in [(1,1),(1,2),(2,1),(2,2),(3,2),(2,3),(3,3),(4,3)]:
        z=a.copy()
        z.stats(b=b,s=m,h=max(0,z.pts-b-m),order='RTE').go('DSTSS')
        if z.failed:continue
        while z.mana<z.mx-100 and z.used[f.SOUTH,'E']<3 and not z.failed:z.go('E')
        if z.failed:continue
        for pre in ([0,1] if needR else [0]):
            r=z.copy().go('DDDDD')
            if pre:r.go('SEW')
            if r.failed:continue
            if r.mana<185:r.go('DDDSEW')
            else:r.go('DDD')
            n=10 if pre or not needR else 9
            r.go('DDD'+'T'*n+'AA')
            if r.failed:continue
            for s2 in [max(3,m),4,5]:
                q=r.copy().stats(s=s2,h=99,order='ER')
                if q.failed:continue
                if q.mana<470:q.go('WW'+'E'*(1 if q.mana>150 else 2)+'SS')
                if q.failed:continue
                q.go('AAAWWWTTWW')
                if q.failed:continue
                for more in [False,True] if needC else [False]:
                    y=q.copy()
                    if more:
                        if y.mana<380:y.go('E')
                        y.go('DDDTTAAA')
                        if y.failed:continue
                    while y.mana<y.mx-105 and y.used[f.MANA,'E']<3 and not y.failed:y.go('E')
                    y.go('SSSSSSA')
                    y=consume(y)
                    if not y or y.failed:continue
                    nr,nt=min(needR,y.burned['RodentAffinity']/55),min(needC,y.burned['CritterAffinity']/75)
                    w=0 if not needC else 30 if not needR else 1.3 if needC/needR<.1 else 10
                    if nr+nt:plans.append(((nr+nt*w)/(y.ticks+70),y))
    return max(plans,key=lambda q:q[0])[1] if plans else None
