"""Offline XP circuit before attempting any sustained Chancellor fights."""
import sub_crates as crates, sub_throne as throne, sub_castle_runway as u
from sub_castle_runway import (Route, c, fc, A, CH, ALT, ALTAR, MINE, VILLAGERS,
                               SEWER, PRIEST, PAWN, CITY_ALTAR, MANA, SHIELD,
                               SWORD, LIFE, SMITH, buy, sim, ceil)
from rapid_finish import SteadyJourney, Budget, base
from collections import Counter
import random,time

def options(v):
    for n in (10,9):
        for h in (0,1,2):
            for s in (3,4,5,6,7):
                if h+s>11:continue
                z=u.market(v,h,s,n,barrel=True)
                if not z:continue
                z=buy(z,[MANA,MANA,SWORD])
                if z.failed or z.sword!=.8:continue
                z.go(A,'T')
                if not z.failed and z.hp>.1:yield z

def enter(a,s=7,h=0,loans=2):
    z=a.copy().go(VILLAGERS[2],'T',VILLAGERS[3],'T'+'R'*loans,PAWN,'E')
    if z.failed or z.gold<26:return
    z.go(MANA,'E',SHIELD,'E',CITY_ALTAR).stats(s=s,h=h,b=99,order='ERT')
    z.go(SEWER,'E','TTT',(60,46),'EEE',(53,48),'EEET',(52,48),'EE')
    if not z.failed:return z

def circuit(z,west=True,sam=False,east=True):
    z=z.copy().go((67,50))
    ether=max(0,min(3-z.used[(67,50),'E'],ceil((z.mx-z.mana+120)/455)))
    z.go('E'*ether,(53,56),'TT',(54,53)).stats(b=99)
    z.go((51,52),'T',(48,48),'EEE',(42,54),'TT',(44,54),'E',(43,54),'E',(40,53)).stats(b=99)
    if z.failed:return
    z.go((31,56),'E',(30,54),'T'*10)
    for p in ((31,57),(34,57)):
        z.go(p,'E'*min(3,ceil((z.mx-z.mana+120)/455)))
    if west:z.go((32,47),'T',(28,48),'T')
    z.go((40,53)).stats(b=99)
    z.go((57,53),'EEE',(54,53))
    if sam:z.go((67,66),'T',(59,68),'EEE')
    z.go((61,55),'E'*(3-z.used[(61,55),'E']),(69,56),'EE',(70,53),'EE')
    if z.failed:return
    if east:
        z.go((79,52),'E',(80,56),'E',(82,56),'T',(86,58),'TT',(91,59),'T',(94,59))
        z.stats(b=99).go((96,57),'T',(96,55),'EE',(97,56),'EE',(94,55),'TEE')
        if z.failed:return
        z.go('T'*max(0,ceil((24+2*z.s['MaxHealth']-z.hp)/2)),(79,52),'EE')
    z.go((67,50),'E'*(3-z.used[(67,50),'E']),MINE,'E',PRIEST,'T',PAWN,'E')
    if not z.failed:return z

def equip(y,pots=2,life=1,forge=4):
    if y.gold<11*pots+12*life+sum(range(5,5+forge)):return
    z=y.copy()
    if pots:z.go(MANA,'E'*pots)
    if life:z.go(LIFE,'E'*life)
    z.go(CITY_ALTAR).stats(b=99)
    if forge:z.go(SMITH,'E'*forge)
    z.go(CH)
    if not z.failed:return z

def ascend(z,limit=60,reset=False,pace=0):
    for n in range(14):
        if z.body>=limit:return z
        for _ in range(18):
            t=z.copy().go('T')
            if reset and z.timer>0:
                # Leaving the tile clears the carry-over attack timer. Spend
                # two crossings only when it avoids damage or mana is capped.
                r=z.copy().go('AD','T')
                if not r.failed and (t.failed or r.hp+10*r.health>t.hp+10*t.health+.1 or
                        (abs(r.hp-t.hp)<.1 and r.health>=t.health and r.mana>=t.mana-10)):
                    t=r
            if t.failed or t.mana<25:break
            z=t
            if z.pts>=13:break
        if not z.pts:break
        z=z.copy().go(ALT).stats(b=99,h=pace if z.body>=45 else 0,order='RT').go(CH)
        if z.failed:break
    return z

def stable(z):
    if not z or z.failed or z.pos!=CH:return
    for cls in (base.RapidJourney,SteadyJourney):
        j=cls(z.v.a,c._report(z))
        try:j.grow(150,80,22)
        except Budget:pass
        if j.b>=120 and j.h>=60:return z

def collection(v):
    for a in options(v):
        for loans in (2,0):
            for s in (6,7,8,9,10):
                z=enter(a,s,0,loans)
                if not z:continue
                y=circuit(z)
                if not y:continue
                for pots,life,forge in [(2,1,4),(2,1,3),(2,2,2),(2,0,5),(2,2,1)]:
                    q=equip(y,pots,life,forge)
                    if q:yield q

def stat(z):
    return (z.body,z.spirit,z.heart,z.forge,round(z.hp,1),z.health,int(z.bank()),round(z.atk(),1),int(z.ticks/60),z.used[CH,'T'],z.failed)

def inspect(v):
    raw=list(collection(v))
    print('options',len(raw),'CH',v.lv(CH,'T'),flush=True)
    for z in sorted(raw,key=lambda z:-z.atk()):
        q=ascend(z)
        if q.body>45 or z.spirit in (7,8) and z.heart==0:
            print(stat(z),'->',stat(q),bool(stable(z)),flush=True)
        if q.body>=60 and stable(q):return q

def finish_prefix(v,quick=False):
    if v.lv(CH,'T')<2:return
    raw=[]
    for a in options(v):
        if a.heart>1 or a.hp<3:continue
        for s in (7,6,8,9,10):
            if a.spirit>s:continue
            z=enter(a,s,0,0)
            if not z:continue
            z=circuit(z)
            if not z:continue
            for heal,forge in [(0,5),(1,4),(1,3),(2,2)]:
                q=equip(z,2,heal,forge)
                if q:raw.append(q)
    seen=set()
    for z in sorted(raw,key=lambda q:(-q.atk()-.5*q.health,min(q.ticks,40000),-q.bank())):
        sig=z.body,z.heart,z.spirit,z.forge,z.health,int(z.bank()/120)
        if sig in seen:continue
        seen.add(sig)
        q=ascend(z,65)
        if q.failed or q.body<65:q=ascend(z,65,True)
        if q.failed or q.body<65:continue
        variants=[q]
        if quick:
            for tempo in (2,3,4):
                y=ascend(z,60,True,tempo)
                if not y.failed and y.body>=60:variants.append(y)
        approved=[]
        for prefix in variants:
            pre=c._report(prefix)
            for cls in (base.RapidJourney,SteadyJourney):
                j=cls(v.a,pre)
                try:j.grow(225 if cls==base.RapidJourney else 240,380,470)
                except Budget:continue
                approved.append((j.time,prefix))
                break
        if approved:return min(approved,key=lambda pair:pair[0])[1]

def practice(v):
    raw=[z for z in options(v) if z.bank()>1500]
    if not raw:return crates.fast(v)
    z=throne.fast(v,raw)
    if not z:return crates.fast(v)
    q=z.copy().go(ALT)
    if not q.failed:
        for _ in range(q.pts):
            t=q.copy().go('T')
            if t.failed or t.mana<10:break
            q=t
        if q.mana>10:z=q
    return z,'Chancellor'

def simple(v,quick=False):
    if v.lv(A,'T')<1:return crates.fast(v)
    if v.lv(CH,'T')>=9:return throne.simple(v)
    z=finish_prefix(v,quick)
    if z:return z,'Stable'
    return practice(v)

def demo(i=819,label='pu0',seed=124,limit=128,policy=None):
    import rapid_finish as ff
    a=sim.load_checkpoint(i,label)
    rng=random.Random(seed)
    roll=20 if seed<0 else lambda:round(rng.uniform(14,26))
    elapsed=0; wall=time.perf_counter(); groups=Counter()
    for j in range(limit):
        v=fc.view(a)
        z,k=(policy or simple)(v)
        assert z and not z.failed and z.hp>0 and z.mana>0
        if not j%20 or not groups[k] or k=='Chancellor':
            print(i,j,k,stat(z),round(elapsed),v.lv(CH,'T'),v.lv(CH,'C'),round(time.perf_counter()-wall,1),flush=True)
        if k=='Stable':
            pre=c._report(z)
            pre['_purchased_life']=z.used[LIFE,'E']
            p=ff.choose(a,pre,diagnostic=True)
            print('Final',p['final'],p['seconds'],round(elapsed+p['seconds']),groups,flush=True)
            return a,z,p
        groups[k]+=1
        sim.city_xp(a,v.rows,z,roll,True)
        elapsed+=z.ticks/60
    print('Incomplete',groups,elapsed)
    return a,z,None


def fast(v):
    return simple(v,quick=True)
