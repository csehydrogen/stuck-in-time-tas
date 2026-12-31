"""RTA-oriented, offline simulator for the city rescue and early Chancellor exploit."""
from tas_city import *
import tas_city as c
from tas_chain_test import load_checkpoint,city_xp
from time import perf_counter
from collections import Counter
import random,sys
import fast_city as fc
def approach(v, train=True, pace=0):
    """Spend on Heart early during barrel practice. Price multiple armor/level choices."""
    for r in raid_prefixes(v):
        # Keep 19 rats for money and 20 rats for armor as separate approaches.
        if r.heart<1 and train:continue
        if pace and r.heart<2:continue
        q=r.copy().stats(b=99,s=4 if r.spirit==3 and v.skills['SpiritControl']>=1 else r.spirit,h=pace or (7 if train else 0),order='ERT')
        q.go((66,46),'E',MINE,'E')
        if q.failed: continue
        for m in (2,3) if not train else (2,):
            z=q.copy().go(VILLAGERS[0],'T',CITY_ALTAR).stats(b=99)
            if z.failed: continue
            z.go(VILLAGERS[1],'T')
            if m==3:z.go(VILLAGERS[2],'T')
            if z.failed:continue
            z.go(PAWN,'E',MANA)
            if z.failed:continue
            if train:
                g=c._shops(z,[MANA]*4)
                g.go(ASSASSIN)
                if g.failed:continue
                # Progress repeated 400-cost barrels in both directions.
                for _ in range(2):
                    w=g.copy().go((92,33))
                    if w.failed:break
                    g=w
                    w=g.copy().go(ASSASSIN)
                    if w.failed:break
                    g=w
                yield g
            else:
                for basket in ([[MANA,SWORD],[MANA,MANA,SWORD],[MANA,MANA,LIFE]] if m==2 else [[MANA,MANA,SWORD,LIFE],[MANA,MANA,MANA,SWORD]]):
                    w=c._shops(z.copy(),basket)
                    if w.failed:continue
                    w.go(ASSASSIN,'T')
                    if not w.failed:yield w
def efficient_post(r, basket, spirit=0, heart=0, extra=0, back=True):
    if r.hp<6 and r.gold>=12 and not r.health:r.go(LIFE,'E')
    for p in (VILLAGERS[2],VILLAGERS[3],VILLAGERS[1]):
        if not r.used[p,'T']:r.go(p,'T')
    if r.failed:return r
    if extra:r.go('R'*extra)
    r.go(PAWN,'E')
    if r.failed:return r
    if r.sword==.8:basket=[p for p in basket if p!=SWORD]
    c._shops(r,basket)
    if r.failed:return r
    r.go(CITY_ALTAR).stats(b=90,s=spirit,h=heart,order='ERT')
    if not r.used[VILLAGERS[0],'T']:r.go(VILLAGERS[0],'T')
    r.go(PRIEST,'T')
    if r.failed:return r
    if r.lv(SMITH,'R')>=15 and r.gold>=5 and r.sword:
        while r.gold>=5+r.forge and r.forge<10 and not r.failed:r.go(SMITH,'E')
    if r.pts and back:r.go(CITY_ALTAR).stats(b=90)
    r.go(CHANCELLOR)
    return r
def pick(v,sprint=False):
    F=v.lv(CHANCELLOR,'T')
    attempts=list(approach(v,False))
    boxes=v.lv((92,31),'C')
    if not attempts:
        valid=list(approach(v))
        if sprint:valid.extend(approach(v,True,9))
        if valid and boxes<25:
            def value(z):
                steps=sum(z.used[(92,y),'C']+2*int(z.used[(92,y),'C']>0) for y in range(28,33))
                return steps/(z.ticks+180)
            return max(valid,key=value),'Boxes'
    if not attempts or v.lv(ASSASSIN,'T')>15 and F>5:
        attempts.extend(x for x in c._attempts(v) if not x.failed)
    if not attempts:
        z=c._castle(v)
        return z,'Fallback'
    if sprint and v.lv(ASSASSIN,'T')>=3:
        for pace in (5,7):attempts.extend(approach(v,False,pace))
    attempts=sorted(attempts,key=lambda x:x.ticks)
    good=[]
    for w in attempts:
        if any(p.hp>=w.hp and p.health>=w.health and p.gold>=w.gold and p.atk()>=w.atk() and p.shield>=w.shield and p.bank()>=w.bank() and p.heart>=w.heart and p.sword>=w.sword and len(p.defeated)<=len(w.defeated) for p in good):continue
        good.append(w)
    merits=[lambda q:q.ticks,lambda q:-q.bank()-q.hp*210,
        lambda q:-(q.hp+10*q.health+q.shield*2+q.gold*.45+8*q.sword+q.bank()*.002),
        lambda q:q.ticks-3*min(3000,q.bank())-q.hp*230-q.atk()*150]
    if sprint:
        merits.extend([lambda q:q.ticks-q.hp*90-q.bank()*.6-2500*int(q.sword>.5),lambda q:q.ticks-q.hp*120-q.bank()*.5])
    good=list(dict.fromkeys(y for metric in merits for y in sorted(good,key=metric)[:3]))
    ranked=[];progress=[]
    for w in good:
        for rep in [1,2,3,4,6,8,10]:
            x=w.copy().go('T'*(rep-1))
            if x.failed:break
            progress.append(x)
            if x.bank()<900 and x.gold<12:continue
            base=[MANA,SWORD,SHIELD]
            alternatives=[(base+[LIFE]*4,0,0,0,True),([MANA,MANA,SWORD,SHIELD,LIFE,LIFE],0,0,0,True),
                ([MANA,SWORD,LIFE,LIFE,LIFE],0,0,0,False),(base,0,0,0,True),
                (base+[LIFE]*3,0,4,0,False)]
            if F>=6:alternatives.extend([(base,0,3,3,False),(base+[LIFE]*4,0,3,4,True)])
            if F>=15:alternatives.extend([(base,8,0,0,True),(base+[LIFE]*3,8,0,0,True),(base+[LIFE]*3,7,0,3,True)])
            for basket,sp,h,extra,back in alternatives:
                u=efficient_post(x.copy(),basket,sp,h,extra,back)
                if u.failed:continue
                q=u.copy().go('T'*14)
                kills=q.used[CHANCELLOR,'T']
                if kills>=7 and v.skills['ManaKill']>=2:
                    score=10000+u.health*100+u.hp+min(8,u.spirit)*35+u.shield*35+u.bank()*.05
                elif kills:
                    score=100+(kills+1.8)/(q.ticks+180)*100000
                else:score=(.1*u.health+1)*10000/u.ticks
                ranked.append((score,u,kills))
    if ranked:
        score,u,kills=max(ranked,key=lambda item:item[0])
        if kills>=7:return u,'Stable'
        if kills:
            u.go('T'*kills)
            return u,'Chancellor'
    z=max(progress,key=lambda x:(x.used[ASSASSIN,'T']+2)/(x.ticks+120))
    if not ranked or v.lv(ASSASSIN,'T')<11:return z,'Assassin'
    if ranked:return u,'Castle'
    return z,'Assassin'
def simulate(a,keys):
    return c._simulate(a,keys)
def choose(a,sprint=False):
    v=parse(a)
    if not v.a['PlayerData'].get('ChancelorGhostHasSpoken'):
        z=c._ghost(v)
        if z:return z,'Ghost'
        raise ValueError('No ghost route')
    def train(p,n):return fc._speak(v,p,n) or c._trainer(v,p,n)
    if v.lv(SMITH,'R')<15:return train(SMITH,15),'Forge'
    if v.skills['ManaKill']<3:return train(CAPORAL,31),'Mana3'
    if v.skills['MaxHealth']<1:return train(PRIEST,7),'Priest'
    if v.skills['DefenseEfficiency']<17:
        z=fc._defense(v,fc._town(v),goal=17) or c._samurai(v,17)
        if z:return z,'Defense17'
    return pick(v,sprint)
def trial(n=500,label='latest',count=300,flag=True):
    a=load_checkpoint(n,label)
    if flag:a['PlayerData']['ChancelorGhostHasSpoken']=True
    v=parse(a)
    sec=0;last=None;now=perf_counter()
    for i in range(count):
        v=parse(a)
        z,action=choose(v)
        if not z:raise AssertionError('no '+action)
        if not i%10 or action!=last:
            print(i,round(sec),action,z.pos,z.failed,'atk',round(z.atk(),1),'H',z.heart,'kills',z.used[CHANCELLOR,'T'],'A',v.lv(ASSASSIN,'T'),'CH',v.lv(CHANCELLOR,'T'),'boxes',v.lv((92,31),'C'),round(perf_counter()-now,1),flush=True)
        last=action
        if action=='Stable':
            print('AT CASTLE',z.info('','')['keys'][-100:], z.mana,z.hp,z.health,z.shield,z.big,z.pots);return
        sec+=z.ticks/60
        city_xp(a,v.rows,z,20,True)
    print('ended',sec)
if __name__=='__main__':trial(*([int(sys.argv[1]),sys.argv[2]] if len(sys.argv)>2 else []))
