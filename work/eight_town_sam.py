from eight_town import *
import ten_hat as hat
import eight_town as ext
import sub_market as market
import sub_village as village
P=(69,56)
Q=(61,55)
F=(57,60)
G=(59,68)
A=(57,59)
def count(v,goal):
    if v.lv(SAMURAI,'R')<12:
        return 'R',max(1,ceil((2790-v.xp(SAMURAI,'R'))/20))
    amount=f.skillxp(goal)-f.skillxp(v.skills['DefenseEfficiency'])-v.a['SkillsData']['Skills']['DefenseEfficiency']['Xp']
    return 'E',max(0,ceil(amount/50))
def reach(y,k,n):
    if k=='E' and y.gold==0:return
    for p in (None,P,Q):
        z=y.copy()
        if p:z.go(p,'E'*(int(c.tr.elements[p][-1])-z.used[p,'E']))
        if z.failed:continue
        z.go(F,'EE')
        if z.failed:continue
        if z.pts:z.go(A).stats(s=99)
        z.go(G,'EEE',SAMURAI)
        if z.failed:continue
        q=c.advance(z,SAMURAI,k,min(n,z.gold) if k=='E' else n)
        if q.used[SAMURAI,k]:return q
def candidates(v):
    raw=hat.express(v)+hat.starts(v)
    raw=better(raw,lambda z:((z.heart,z.spirit,z.body,z.sword),z.hp*18+z.bank()-z.ticks*.54,z))
    pool=hat.late(v,hat.noelder(v,raw)+hat.elder(v,raw))
    if pool:return pool
    for y in village.collection(v):
        r=y.copy().go(CITY_ALTAR).stats(h=99).go(PRIEST,'T')
        if r.failed or r.hp<.65:continue
        r.go(SEWER,'E',BONFIRE,'EEEE')
        if not r.failed:pool.append(r)
    if not pool:
        x=village.quick(v)
        if x:pool.append(x)
    return pool
def finish(z):
    while z and z.loot['tails'] and z.pos==BONFIRE:
        a=z.copy().go('E')
        if a.failed:break
        z=a
    return z
def pairs(v,goal=9,ratio=2.4,extra=0):
    k,n=count(v,goal)
    raw=candidates(v)
    if not raw:return None
    z=finish(min(raw,key=lambda z:z.ticks))
    if not n:return z
    rate=ratio if k=='R' else ratio*1.5
    best=(z.ticks,0,z)
    for y in better(raw,lambda z:((z.heart,z.spirit,z.gold),-z.ticks+min(z.bank(),330)*.25,z)):
        if y.ticks>best[0]+1750:continue
        q=reach(y,k,n)
        if not q:continue
        score=q.ticks-(q.used[SAMURAI,k]+(2 if k=='R' else 0))*60*rate
        if score<best[0]:best=(score,q.used[SAMURAI,k],q)
    return best[-1]
def install(goal=9,rate=2.4):
    market.burns=lambda v:pairs(v,goal,rate)
    ext.install(1)
def sam_stocks(v):
    raw=hat.express(v)+hat.starts(v)
    grain=better(raw,lambda z:((z.heart,z.spirit,z.body,z.sword),z.hp*18+z.bank()-z.ticks*.54,z))
    paths=hat.noelder(v,grain)+hat.elder(v,grain)
    ranked=better(paths,lambda z:((z.heart,z.spirit,z.body,z.sword,z.gold),z.hp*55+z.bank()-z.ticks*.53,z))
    opts=[]
    for x in ranked:
        for h in (0,8,99):
            y=x.copy().stats(h=h,b=99,order='RT')
            for cart in (False,True):
                if cart and y.gold<12:continue
                z=y.copy().go(VILLAGERS[1],'T')
                if cart:z.go(MANA,'E')
                z.go(VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E',CITY_ALTAR)
                if not z.failed:opts.append(z)
    ranked=better(opts,lambda z:((z.heart,z.spirit,z.pts,z.gold//6),z.hp*12+z.bank()-z.ticks*.74,z))
    for x in ranked:
        for s in (6,7,8,9,10,11,12,13,14):
            y=x.copy().stats(s=s,h=99,order='ER')
            if y.spirit<s or y.heart<5:continue
            yield y
def direct(v,goal=9):
    k,n=count(v,goal)
    shots=[]
    for z in better(sam_stocks(v),lambda z:((z.heart,z.spirit,z.gold//6),z.bank()+.8*z.hp-z.ticks*.8,z)):
        for pot in (3,4,5):
            if pot*12+1>z.gold:continue
            y=c._shops(z.copy(),[MANA]*pot)
            if y.failed:continue
            if not y.used[PRIEST,'T'] and y.hp>7:y.go(PRIEST,'T')
            y.go(SEWER,'E')
            if y.pos!=MINE or y.failed:continue
            shots.append(y)
    r=[]
    for a in better(shots,lambda z:((z.heart,z.spirit,z.gold//6),z.mana+z.big*z.mx*.895+z.pots*650-z.ticks*.7,z)):
        y=a.copy()
        y.go(F,'EE',G,'EEE',SAMURAI)
        if not y.failed:
            b=c.advance(y,SAMURAI,k,min(y.gold,n) if k=='E' else n)
            if b.used[SAMURAI,k]:r.append(b)
    return c.best(r,SAMURAI,k)
def fit(goal=9,rate=2.4):
    install(goal,rate)
    original=market.sam
    def sam(v,t):
        q=direct(v,t)
        a=original(v,t)
        return c.best([z for z in (q,a) if z],SAMURAI,count(v,t)[0])
    market.sam=sam
