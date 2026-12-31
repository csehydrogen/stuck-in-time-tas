"""In-memory city segment, from password to the Chancellor's ghost."""
from math import ceil
from collections import Counter
import tas_city as c
import fast_city as fc
from fast_city import (f,BAT,WOLF,BEAST,ELDER,FLY,SEWER,MINE,CAPORAL,SMITH,PRIEST,NECRO,
                       BONFIRE,ALTAR,CITY_ALTAR,PAWN,MANA,LIFE,SWORD,SHIELD,BOOTS,VILLAGERS,EAST,SAMURAI)

def provision(v):
    for r in fc.prefixes(v):
        for s in (6,7,8,9):
            z=r.copy().stats(b=99,s=s,order='ET').go((66,46),'E',MINE,'TTT')
            if z.failed:continue
            y=z.copy().go(FLY,'E',(52,48),'EEE',ELDER,'EEE',FLY,'EE')
            if y.failed or y.pots<4:
                w=z.copy().go(FLY,'EE',(52,48),'EEE',ELDER,'EEE',FLY,'E')
                if not w.failed and (y.failed or w.bank()>y.bank()):y=w
            if y.failed:continue
            yield y.copy()
            yield y.go((71,44),'E')

def cross(v):
    for r in provision(v):
        if r.failed or r.gold:continue
        r.go((79,52),'EEE',(80,56),'E')
        if r.failed:continue
        z=r.go((82,56),'T',(86,58),'TT',WOLF,'T',EAST)
        if z.failed:yield z;continue
        for s in {z.spirit,10}:
            y=z.copy().stats(s=s,b=99,order='ET')
            y.go((97,56),'EE',(96,55),'EE').heal((94,55)).go(BEAST,'T')
            yield y

def sewer(v):
    limit=max(1,ceil((2175-v.xp(SEWER,'E'))/20))
    opts=[]
    for z in cross(v):
        z.checkpoint=z.used[WOLF,'T']+int(z.used[(94,55),'E']>0)+z.used[BEAST,'T']
        if z.failed:opts.append(z);continue
        direct=z.copy().go(SEWER)
        if not direct.failed:
            opts.append(c.advance(direct,SEWER,'E',limit))
        opts.append(direct)
        if z.bank()<2000:continue
        for more in (True,False):
            q=z.copy()
            if more:q.go(VILLAGERS[2],'T')
            q.go(PAWN,'E',MANA)
            if q.failed:continue
            c._shops(q,[MANA]*4)
            if q.failed:continue
            if q.hp>5.5 and q.bank()>1800:
                x=q.copy().go(VILLAGERS[1],'T',PAWN,'E',MANA)
                if x.hp>.8 and not x.failed:
                    c._shops(x,[MANA]*2)
                    x.go(CITY_ALTAR).stats(h=99)
                    opts.append(c.advance(x,SEWER,'E',limit))
            q.go(CITY_ALTAR).stats(h=99)
            opts.append(c.advance(q,SEWER,'E',limit))
    viable=[z for z in opts if z.hp>=.75]
    if viable:opts=viable
    good=[z for z in opts if z.used[SEWER,'E']]
    if not opts:return fc.sewer(v)
    if good:
        return max(good,key=lambda z:((z.used[SEWER,'E']+2)/(z.ticks+150),z.hp))
    return max(opts,key=lambda z:(z.checkpoint+.11*z.heart+z.used[BEAST,'T']*(52-z.pos[1])*.025,-z.ticks))

def play(v,villager=14,early=True):
    v=fc.view(v)
    if v.skills['GhostVision']:
        return (None,'done') if v.a['PlayerData'].get('ChancelorGhostHasSpoken') else (ghost(v),'Ghost')
    if v.lv(SEWER,'E')>=20:
        extra=town(v)
        if v.skills['VillagerAffinity']<villager:
            y=burn(v,extra)
            if not y or y.ticks>65*60:
                y=burn(v,extra+[z for z in fc._town(v) if z.hp>.65]) or y
            if y:return y,'Town'
        if v.skills['DefenseEfficiency']<17:
            y=fc._defense(v,extra,17)
            if y:return y,'Samurai'
        t=fc._town(v)
        y=swamp(v,t)
        if y and y.used[NECRO,'R']>=15:return y,'Swamp'
        z=fc._swamp(v,t)
        if y and z:
            if y.used[NECRO,'R'] or z.used[NECRO,'R']:
                return c.best([y,z],NECRO,'R'),'Swamp'
            if y.used[(79,74),'T']>=z.used[(79,74),'T'] and y.ticks<z.ticks:return y,'Swamp'
        if z:return z,'Swamp'
    if v.skills['PotionAffinity']>=2 and v.lv(SEWER,'E')<10:return sewer(v),'East'
    return fc.play(v,villager=villager,early=early)

def ghost(v):
    opts=[]
    for z in town(v):
        y=z.copy().go(PAWN,'E',MANA,'EE',c.GHOST)
        if y.failed:continue
        while y.spent<5950 and not y.failed:y.go('R')
        y.go('R')
        if not y.failed and y.hp>.75:opts.append(y)
    return min(opts,key=lambda z:z.ticks,default=None) or c._ghost(v)

def trial(i=608,n=300,seed=-1,stop='Ghost'):
    import tas_chain_test as tt
    import time,random
    a=tt.load_checkpoint(i,'final124')
    rng=random.Random(seed)
    roll=20 if seed<0 else lambda:round(rng.uniform(14,26))
    loops=Counter()
    cost=Counter()
    started=time.time()
    worst=100
    for j in range(n):
        v=fc.view(a)
        z,k=play(v)
        if not z:break
        if k=='East' and z.used[SEWER,'E']:k='Sewer'
        if k=='Swamp' and z.used[NECRO,'R']:k='NecroTalk'
        if not loops[k]:print(j,k,z.body,z.spirit,z.heart,int(z.ticks/60),z.failed,flush=True)
        loops[k]+=1
        cost[k]+=round(z.ticks/60,3)
        if not z.failed:worst=min(worst,z.hp)
        tt.city_xp(a,v.rows,z,roll,True)
        if z.used[ELDER,'R']:
            a['SkillsData']['Skills']['PotionAffinity']['Lvl']=sum(v.lv(ELDER,'R')>=n for n in (8,20,35,47,56))
        if k==stop:break
    print(i,int(sum(cost.values())),[(k,loops[k],round(t)) for k,t in cost.items()], round(time.time()-started,1),round(worst,2),flush=True)
    return a

def raid(v):
    # Use city combat from spawn to credit ManaKill on both rat nests.
    # Run doesn't apply the wood item or automatic rat-cape conversion.
    # These are added after their actual keys have completed.
    if hasattr(v,'quick_prefix'):return v.quick_prefix
    routes=[]
    for h in range(6,1,-1):
        s=4
        r=fc.Fast(v).go('WD'+'T'*10+'AASS')
        r.stats(h=h,s=s,b=99,order='ERT').go('DSTSS')
        if r.failed:continue
        if r.mana<420:r.go('E')
        r.go('DDDDWWE')
        if r.failed:continue
        r.sword=.2
        r.go('SSDDDDS')
        if r.failed:continue
        if r.mana<170:r.go('E')
        r.go('WDDD'+'T'*10+'AA')
        if r.failed:continue
        if v.skills['RodentCape']:r.shield=v.skills['RodentCape']
        r.stats(b=99)
        r.go('WWEESSAAAWWWTTWWDDDTTAAAEEEWWWW')
        if not r.failed:routes.append(r)
    v.quick_prefix=routes
    return routes

def city_bases(v):
    if hasattr(v,'quick_bases'):return v.quick_bases
    opts=[]
    for q in raid(v):
        if q.heart<2:continue
        for s in (4,6,8):
            r=q.copy().stats(b=99,s=s,order='ET').go((66,46),'E')
            if r.failed:continue
            plain=r.copy().go(MINE,'E')
            if not plain.failed:opts.append(plain)
            bat=r.go(MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
            if bat.failed:continue
            for m in (False,True):
                y=bat.copy()
                if m:y.go('T',FLY,'TE')
                else:y.go(FLY,'EE')
                if y.failed:continue
                t=y.copy().go(MINE,'E')
                if not t.failed:opts.append(t)
                if m:
                    y.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-y.hp)/2)),MINE,'E')
                    if not y.failed:opts.append(y)
    v.quick_bases=opts
    return opts

def town(v):
    possible=[]
    for x in city_bases(v):
        if x.bank()<900:continue
        z=x.copy().go(VILLAGERS[0],'T',CITY_ALTAR)
        if z.failed:continue
        for h in (0,10):
            y=z.copy().stats(h=h,b=99,order='RT')
            if y.gold<12:y.go(PAWN,'E')
            y.go(VILLAGERS[1],'T',MANA,'E',VILLAGERS[2],'T',VILLAGERS[3],'T')
            if y.failed or y.hp<.75:continue
            possible.append(y)
    return possible

def swamp(v,t):
    candidates={}
    for z in t:
        if z.eaten>=2 or z.gold<3 or z.sword<.5 or z.failed:continue
        y=z.copy().go(PAWN,'E',CITY_ALTAR)
        if y.failed:continue
        for s in (8,9,10):
            for h in range(1,9):
                r=y.copy().stats(s=s,h=h,b=99,order='ERT')
                if r.failed or r.gold<66:continue
                k=(r.heart,r.spirit)
                score=r.ticks/60-.02*min(5500,r.bank())-4*r.hp
                if k not in candidates or score<candidates[k][0]:candidates[k]=score,r
    results=[]
    talks=max(1,ceil((2175-v.xp(NECRO,'R'))/20))
    for _,base in candidates.values():
        z=base.copy()
        z.go(PRIEST,'T',CITY_ALTAR).stats(b=99)
        c._shops(z,[MANA]*3+[SHIELD,BOOTS])
        z.go(BEAST,'T',(94,55),'EEE',(96,55),'EE',(97,56),'EE',EAST).stats(b=99)
        z.go(WOLF,'T',EAST).stats(b=99)
        if z.failed:continue
        for bat in (False,True):
            y=z.copy()
            if bat:y.go(BAT,'T')
            y.go((88,70),'T',(83,71),'T')
            if y.failed:continue
            y.heal((82,72))
            if y.failed:continue
            for bat2 in (True,False):
                r=y.copy()
                if bat2:r.go((79,68),'T')
                r.go((79,74),'T')
                if r.failed and r.failed!='mana':continue
                r.go((89,81),'EEE')
                x=c.advance(r,NECRO,'R',talks)
                if x.hp<.75:continue
                x.checkpoint=sum(x.used[p,'T'] for p in ((83,71),(79,74)))
                results.append(x)
    if not results:return None
    if any(y.used[NECRO,'R'] for y in results):return c.best(results,NECRO,'R')
    return max(results,key=lambda r:(r.checkpoint,-r.ticks))

def burn(v,extra):
    # Up to six extra seconds per priest kill for persistent BodyControl XP.
    opts=[]
    for z in extra:
        n=z.loot['hats']
        if n<2:continue
        q=z.copy().go(CITY_ALTAR).stats(h=99)
        for priest in (False,True):
            y=q.copy()
            if priest:y.go(PRIEST,'T')
            if y.failed or y.hp<.75:continue
            y.go(SEWER,'E')
            if y.pos!=MINE:continue
            y.go(BONFIRE,'E'*n)
            if not y.failed:opts.append(y)
    return min(opts,key=lambda r:(r.ticks+130-400*r.used[PRIEST,'T'])/r.burned['VillagerAffinity'],default=None)
