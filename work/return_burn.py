"""Offline return to the forest after learning ManaKill. The caller owns XP updates."""
from math import ceil
from rapid_castle import Route as Base
from tas_city import BONFIRE
from tas_forest import skillxp

class Route(Base):
    def copy(self):
        z=super().copy()
        z.__class__=Route
        return z
    def step(self,k):
        # Rats have the same fire cost and player XP as tails but lower priority.
        rat=(self.pos==BONFIRE and k=='E' and self.loot['rats']
             and not (self.loot['hats'] or self.loot['tails']))
        if rat:self.loot['tails']=1
        super().step(k)
        if rat:
            self.loot['tails']=0
            if not self.failed:
                self.burned['CritterAffinity']-=75
                self.burned['RodentAffinity']+=55
                self.loot['rats']-=1
                self.burns+=1
        elif self.pos==BONFIRE and k=='E' and not self.failed:
            self.tails+=1

def remaining(v,key,goal,xp):
    return max(0,ceil((skillxp(goal)-v.s[key,'xp'])/xp))

def harvest(y,r,c):
    if y.failed:return
    assert y.pos==BONFIRE
    k=min(y.loot['rats'],max(0,r-y.burns))+y.loot['tails']
    if not k:return y
    for _ in range(k):
        if y.mana <= 200/(1+y.lv(BONFIRE,'E')/20)**.8+1:break
        y.go('E')
    return y

def runs(v,r,c):
    first=Route(v).go('WD'+'T'*10+'AA')
    if first.failed:return
    options=[(2,2),(2,3),(3,2),(3,3),(1,2),(1,3),(2,4),(3,4)]
    if v.s['RodentAffinity']>=40:options=options[:6]
    for b,m in options:
        z=first.copy().go('SS').stats(b=b,s=m,h=max(0,first.pts-b-m),order='RTE')
        z.go('DSTSS')
        if z.failed or z.mana<60:
            z=first.copy().go('ESS').stats(b=b,s=m,h=max(0,first.pts-b-m),order='RTE')
            z.go('DSTSS')
        if z.failed:continue
        while z.mana<z.mx-165 and z.used[z.pos,'E']<3 and not z.failed:z.go('E')
        if z.failed:continue
        a=z.copy().go('DDDDDS')
        if a.failed:continue
        if not c:
            q=harvest(a.copy(),r,c)
            if q:yield q
        for n in (1,6,10,0):
            if n:
                y=a.copy().go('E'*n+'DDD')
                if y.failed:continue
                if y.mana<520:y.go('E')
                if y.mana<280:y.go('E')
                y.go('WDDD'+'T'*10+'AA')
            else:y=z.copy().go('D'*11+'T'*9+'AA')
            if y.failed:continue
            for bonus in (0,1):
                if not c and bonus:continue
                q=y.copy().stats(b=b+bonus,h=99,order='TR')
                if not c:
                    out=harvest(q.go('ASAAA'),r,c)
                    if out:yield out
                    if q.failed or q.loot['rats']>0:
                        out=harvest(y.copy().stats(h=99).go('WWEESSASAAA'),r,c)
                        if out:yield out
                    continue
                for fill in ('','WWESS','WWEESS'):
                    u=q.copy().go(fill+'AAAWWWTTWW')
                    if u.failed:continue
                    if r==0:
                        p=u.copy().go('EDDDTTAAA')
                        if not p.failed:
                            if p.mana<430:p.go('E')
                            out=harvest(p.go('SSSSSSA'),r,c)
                            if out:yield out
                    if u.mana<u.mx-155:u.go('E')
                    if u.mana<u.mx-270:u.go('E')
                    if u.mana<u.mx-380:u.go('E')
                    out=harvest(u.go('SSSSSSA'),r,c)
                    if out:yield out
                    if out and out.loot['rats']==0:break

def farm(v,rod=56,crit=21):
    r=remaining(v,'RodentAffinity',rod,55)
    c=remaining(v,'CritterAffinity',crit,75)
    if not r and not c:return None
    weight=2 if r>10*c else 5 if r>6*c else 15
    return max((z for z in runs(v,r,c) if not z.failed and (z.burns or z.tails)),
        key=lambda z:(min(r,z.burns)+weight*min(c,z.tails))/(z.ticks+65),default=None)

def trial(m=3,start=399,label='order124'):
    from rapid_castle import sim,fc
    a=sim.load_checkpoint(start,label)
    a['SkillsData']['Skills']['RodentCape']['Lvl']=1
    a['SkillsData']['Skills']['ManaKill']['Lvl']=m
    elapsed=0
    for i in range(400):
        v=fc.view(a)
        z=farm(v)
        if z is None:
            print('Done',m,i,round(elapsed),v.s['RodentAffinity'],v.s['CritterAffinity'],flush=True)
            assert v.s['RodentAffinity']>=56 and v.s['CritterAffinity']>=21
            return elapsed
        q=Route(v).go(z.keys)
        assert not q.failed and q.burned==z.burned and q.used==z.used
        sim.city_xp(a,v.rows,z,20,True)
        elapsed+=z.ticks/60
    raise RuntimeError('No handoff')

if __name__=='__main__':
    for m in (3,2,1):trial(m)
