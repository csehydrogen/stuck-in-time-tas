from sub_market import *
import sub_market as m,sub_village as vj
def start(v):
    out=[]
    for q in north(v):
        if q.heart<3:continue
        for s in (3,4):
            z=q.copy().stats(s=s,b=99,order='ET')
            z.go((66,46),'E')
            if z.failed:continue
            for chest in (False,True):
                x=z.copy()
                if chest:x.go((71,44),'E')
                x.go(MINE,'E',PRIEST,'T',VILLAGERS[0],'T',CITY_ALTAR)
                if not x.failed:out.append(x)
            for variant in (1,2):
                x=z.copy().go(FLY)
                if variant==1:x.heal(FLY)
                else:x.go('EEE')
                x.go(MINE,'E',PRIEST,'T',VILLAGERS[0],'T',CITY_ALTAR)
                if not x.failed:out.append(x)
    return better(out,lambda z:((z.heart,z.sword,z.spirit,z.gold,z.pots),z.hp*60+z.bank()-z.ticks*.7,z))

def market(v):
    pool=[]
    for x in start(v):
        if x.heart<4:continue
        for what in (0,8,99):
            y=x.copy().stats(h=what,b=99,order='RT')
            y.go(VILLAGERS[1],'T',VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E',CITY_ALTAR)
            if y.failed or y.hp<.4:continue
            pool.append(y)
    return pool
def direct(v,pt,target,key='R'):
    left=max(1,ceil((7.5*target*(target+19)-v.xp(pt,key))/19))
    opts=[]
    for y in market(v):
        for sp in (6,8,10,12):
            z=y.copy().stats(s=sp,h=99,order='ER')
            c._shops(z,[MANA]*5)
            if not z.failed:opts.append(z)
    p=better(opts,lambda z:((z.heart,z.spirit),min(z.mana+z.pots*650+z.big*z.mx*.89,left*210)-z.ticks*.4,z))
    return c.best([c.advance(q,pt,key,left) for q in p],pt,key)

import sub_talk as st
def combine(v,pt,target,key='R'):
    if v.skills['VillagerAffinity']>=10 and pt in (CAPORAL,SMITH):
        y=direct(v,pt,target,key)
        a=m0(v,pt,target,key)
        if not y:return a
        if not a:return y
        return c.best([y,a],pt,key)
    if pt!=CAPORAL or v.skills['MaxHealth'] or v.lv(PRIEST,'R')>=7:return m0(v,pt,target,key)
    left=max(1,ceil((7.5*target*(target+19)-v.xp(pt,key))/19))
    opts=[]
    for q in north(v)+fc.prefixes(v):
        if q.heart<3 or q.hp<.6:continue
        for s in (4,5,6,8):
            r=q.copy().stats(s=s,h=99,order='ER')
            r.go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE',FLY)
            if r.failed:continue
            for heal in (False,True):
                y=r.copy()
                if heal and y.s['EatThem'] and y.eaten<2*y.s['EatThem'] and y.hp<22+2*y.s['MaxHealth']:
                    y.go('TE')
                    y.go('T'*max(0,ceil((24+2*y.s['MaxHealth']-y.hp)/2)))
                else:y.go('EE')
                y.go(MINE,'E',PRIEST,'RT')
                if not y.failed and y.hp>.75:opts.append(y)
    a=better(opts,lambda z:((z.heart,z.spirit),z.bank()-z.ticks*.55,z))
    y=c.best([c.advance(z,pt,key,left) for z in a],pt,key)
    if not y or not y.used[pt,key]:return m0(v,pt,target,key)
    return y
def install(i):
    global m0
    m0=m.speak
    m.speak=combine
    import ten_town
    ten_town.install(i)
