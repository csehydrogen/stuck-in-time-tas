from eight_town import *
import ten_hat as hat
def markets(v):
    raw=hat.express(v)+hat.starts(v)
    grain=better(raw,lambda z:((z.heart,z.spirit,z.body,z.sword),z.hp*18+z.bank()-z.ticks*.54,z))
    paths=hat.noelder(v,grain)+hat.elder(v,grain)
    if max((z.heart for z in paths),default=0)<6:
        paths+=vj.variants(v)
    choices=better(paths,lambda z:((z.heart,z.spirit,z.used[PRIEST,'T'],z.gold,z.sword),z.hp*45+z.bank()-z.ticks*.28,z))
    partial=[]
    for y in choices:
        if y.heart<4:continue
        for high in (0,99):
            z=y.copy().stats(h=high,b=99,order='RT')
            for j in range(1,5):
                if j>=2:z.go(VILLAGERS[j-1],'T')
                if z.failed or z.hp<.5:break
                if j==1 and z.gold<12:continue
                q=z.copy().go(PAWN,'E',CITY_ALTAR)
                if q.failed:continue
                partial.append(q)
    return better(partial,lambda z:((z.heart,z.gold//12,z.pts,z.spirit),z.hp*10+z.bank()-z.ticks*.4,z))
def loadout(v):
    raw=[]
    for q in markets(v):
        for s in (5,7,9,11,13):
            z=q.copy().stats(h=99,s=s,order='ER')
            if z.spirit<s and s>5 and z.spirit<=s-2:continue
            c._shops(z,[MANA]*5)
            if z.failed:continue
            if not z.used[PRIEST,'T'] and z.hp>9:z.go(PRIEST,'T')
            if not z.failed and z.hp>.45:raw.append(z)
    return better(raw,lambda z:((z.heart,z.spirit),z.mana+z.pots*650+z.big*z.mx*.895-z.ticks*.69,z))
def talk(v,pt,target,key='R'):
    n=max(1,ceil((7.5*target*(target+19)-v.xp(pt,key))/20))
    opts=[]
    for z in loadout(v):
        b=c.advance(z,pt,key,n)
        if b.used[pt,key]:opts.append(b)
    return c.best(opts,pt,key)
def install(i):
    old=m.speak
    def smarter(v,pt,target,key='R'):
        if v.skills['ManaKill']>=2 and pt in (CAPORAL,SMITH,SEWER):
            y=talk(v,pt,target,key)
            if y and y.used[pt,key] and v.xp(pt,key)<7.5*target*(target+19)-250:return y
        return old(v,pt,target,key)
    m.speak=smarter
