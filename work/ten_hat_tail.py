"""Offline planner for the hat-gathering city visits."""
import sub_village as vj,sub_market as m
from sub_market import *
def express(v):
    raw=[]
    for h in (6,7,8,9):
        for s in (2,3):
            z=ca.Route(v).go('WD'+'T'*10+'AASS')
            z.stats(b=99,h=h,s=s,order='RET').go('DSTSS')
            if z.failed:continue
            if z.mana<450:z.go('E')
            z.go('D'*11+'T'*10+'AA')
            if z.failed:continue
            for pace in (0,9):
                y=z.copy().stats(s=3,h=pace,b=99,order='ERT')
                if y.mana<380:y.go('WWEESS')
                y.go('AAAWWWTTWW')
                if y.failed:continue
                y.go('E'*min(3,max(0,ceil((y.mx-y.mana)/450))),'DDDTT')
                if y.failed:continue
                y.go((71,44),'E',ALTAR)
                if y.failed:continue
                for high,mp in ((0,3),(0,4),(0,5),(9,3),(9,4),(11,3)):
                    q=y.copy().stats(b=99,h=high,s=mp,order='ERT').go((66,46),'E')
                    if not q.failed:raw.append(fc._fast(q))
    return better(raw,lambda z:((z.heart,z.spirit,z.sword,z.body),z.hp*50+z.bank()-z.ticks*.3,z))
def starts(v):
    raw=[]
    for q in north(v):
        if q.heart<4:continue
        for pace,s in [(0,3),(0,4),(0,5),(7,3),(9,3),(9,4),(11,3)]:
            z=q.copy().stats(b=99,s=s,h=pace,order='ERT')
            if z.failed or z.body<5:continue
            for sword in (False,True):
                x=z.copy()
                if sword:x.go((71,44),'E')
                if x.failed:continue
                x.go((66,46),'E')
                if not x.failed:raw.append(x)
    return better(raw,lambda z:((z.heart,z.spirit,z.sword,z.body),z.hp*50+z.bank()-z.ticks*.3,z))
def noelder(v,raw):
    candidates=[]
    for x in raw:
        for mode in (0,1,2):
            y=x.copy()
            if mode==1:y.go(FLY,'EEE')
            if mode==2:y.heal(FLY)
            y.go(MINE,'E',PRIEST,'T',VILLAGERS[0],'T',CITY_ALTAR)
            if not y.failed and y.hp>.5:candidates.append(y)
    return candidates
def elder(v,raw):
    candidates=[]
    for x in raw:
        if x.hp<7:continue
        for count in [0,1,3]:
            y=x.copy().go(MINE,'T'*count,FLY,'E',(52,48),'EEE',ELDER,'E'*count,'T',FLY)
            if y.failed:continue
            if y.hp<21:
                y.go('TE')
                y.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-y.hp)/2)))
            else:y.go('EE')
            y.go(MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
            if not y.failed and y.hp>.5:candidates.append(y)
    return candidates
def late(v,opts):
    init=better(opts,lambda z:((z.heart,z.spirit,z.sword,z.body,z.gold,z.pots),z.hp*60+z.bank()-z.ticks*.9,z))
    rankings=[]
    for x in init:
        for h in ({0,99,8} if x.heart<8 else {0,99}):
            y=x.copy().stats(h=h,b=99,order='RT')
            y.go(VILLAGERS[1],'T')
            if y.gold>=12:y.go(MANA,'E')
            y.go(VILLAGERS[2],'T',VILLAGERS[3],'T')
            if y.failed or y.hp<.5:continue
            y.go(CITY_ALTAR).stats(h=99)
            if not y.used[PRIEST,'T']:y.go(PRIEST,'T')
            if y.failed or y.hp<.5:continue
            y.go(SEWER,'E',BONFIRE,'EEEE')
            if not y.failed:rankings.append(y)
    return rankings
def quick(v):
    raw=express(v)+starts(v)
    raw=better(raw,lambda z:((z.heart,z.spirit,z.body,z.sword),z.hp*18+z.bank()-z.ticks*.54,z))
    opts=late(v,noelder(v,raw)+elder(v,raw))
    base=min(opts,key=lambda z:z.ticks,default=None) or vj.quick(v)
    if not base:return base
    if v.skills['CritterAffinity']>=20:return base
    choice=(base.ticks,base)
    for z in [base]+opts:
        if z.ticks>base.ticks+225:continue
        n=min(z.loot['tails'],max(0,ceil((f.skillxp(20)-f.skillxp(v.skills['CritterAffinity'])-v.a['SkillsData']['Skills']['CritterAffinity']['Xp'])/75)))
        while n:
            y=z.copy().go('E'*n)
            if not y.failed:
                if y.ticks-n*55<choice[0]:
                    choice=y.ticks-n*55,y
                break
            n-=1
    return choice[1]
def install():
    m.burns=quick
