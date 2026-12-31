from sub_market import *
import sub_market as m
original=m.burns
def variants(v):
    passed=[]
    for q in north(v):
        if q.heart<4:continue
        for pace in (0,7,9):
            z=q.copy().stats(b=99,h=pace,order='RT').go((66,46),'E')
            if z.failed:continue
            for count in (0,1,3):
                x=z.copy().go(MINE,'T'*count,FLY,'E',(52,48),'EEE',ELDER,'E'*count,'T',FLY)
                if x.failed:continue
                if x.hp<21:
                    x.go('TE')
                    x.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-x.hp)/2)))
                else:x.go('EE')
                x.go(MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
                if not x.failed:passed.append(x)
    return better(passed,lambda z:((z.heart,z.spirit,z.body,z.pots),z.hp*75+z.bank()-z.ticks*.42,z))
def collection(v):
    opts=[]
    for q in variants(v):
        for h in (0,8,99):
            y=q.copy().stats(h=h,b=99,order='RT')
            y.go(VILLAGERS[1],'T',MANA,'E',VILLAGERS[2],'T',VILLAGERS[3],'T')
            if y.failed or y.hp<.5:continue
            opts.append(y)
    return better(opts,lambda z:((z.heart,z.spirit,z.body,z.pots),z.hp*44+z.bank()-z.ticks*.46,z))
def quick(v):
    opts=[]
    for y in collection(v):
        r=y.copy().go(CITY_ALTAR).stats(h=99).go(PRIEST,'T')
        if r.failed or r.hp<.65:continue
        r.go(SEWER,'E',BONFIRE,'EEEE')
        if not r.failed:opts.append(r)
    z=min(opts,key=lambda r:r.ticks,default=None)
    return z if z else original(v)

from sub_swamp import *
import sub_swamp as sw
import sub_market as market
def stocks(v):
    passed=[]
    for q in list(fc._rich(v))+market.rich(v):
        if q.gold<15 or q.eaten>=2 or q.heart<2:continue
        z=q.copy()
        z.go(PRIEST,'T',VILLAGERS[0],'T',CITY_ALTAR).stats(b=99).go(VILLAGERS[1],'T',VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E',CITY_ALTAR)
        if z.failed or z.gold<78:continue
        passed.append(z)
    return better(passed,lambda r:((r.heart,r.spirit,r.sword),r.hp*45+r.pots*650+r.mana-r.ticks*.45,r))
def weaponry(v):
    groups=stocks(v)
    arms=[]
    for z in groups:
        for s in range(6,13):
            for h in range(max(2,z.heart),min(9,z.heart+z.pts)+1):
                r=z.copy().stats(s=s,h=h,b=99,order='ERT')
                if r.failed or r.spirit<s or r.heart<h:continue
                arms.append(r)
    arms=better(arms,lambda r:((r.heart,r.spirit,r.sword>=.5),r.hp*90+r.body*220+r.pots*650+r.mana-r.ticks*.45,r))
    approved=[]
    for a in arms:
        for cart in [[MANA]*3+[SWORD],[MANA]*4] if a.sword>=.5 else [[MANA]*3+[SWORD]]:
            z=a.copy()
            ca.buy(z,cart+[SHIELD,BOOTS])
            if not z.boots or z.failed:continue
            z.go(BEAST,'T',(94,55),'EEE',(96,55),'EE',(97,56),'EE')
            if z.failed:continue
            for extra in (False,True):
                y=z.copy()
                if extra:y.go(CRIT,'T')
                y.go(EAST).stats(b=99).go(WOLF,'T',EAST).stats(b=99)
                if not y.failed:approved.append(y)
    return better(approved,lambda z:((z.heart,z.spirit,z.sword,z.health),score(z),z))

def western(v):
    groups=[z for z in stocks(v) if z.eaten==0]
    arms=[]
    for z in groups:
        for s in range(7,14):
            for h in range(max(2,z.heart),min(9,z.heart+z.pts)+1):
                r=z.copy().stats(s=s,h=h,b=99,order='ERT')
                if r.failed or r.spirit<s or r.heart<h:continue
                arms.append(r)
    arms=better(arms,lambda r:((r.heart,r.spirit,r.sword>=.5),r.hp*90+r.body*220+r.pots*650+r.mana-r.ticks*.45,r))
    approved=[]
    for a in arms:
        for cart in [[MANA]*3+[SWORD],[MANA]*4] if a.sword>=.5 else [[MANA]*3+[SWORD]]:
            z=a.copy()
            ca.buy(z,cart+[SHIELD,BOOTS])
            if not z.boots or z.failed:continue
            z.go(SEWER,'E',(79,52),'EEE',(80,56),'E',(82,56),'T',(86,58),'TT',WOLF,'T',EAST).stats(b=99)
            if z.failed:continue
            for extra in (False,True):
                y=z.copy()
                if extra:y.go(BEAST,'T')
                y.go(CRIT,'T',(97,56),'EE',(96,55),'EE').heal((94,55)).go(EAST).stats(b=99)
                if not y.failed:approved.append(y)
    return better(approved,lambda z:((z.heart,z.spirit,z.sword,z.health),score(z),z))

def test(v):
 n=max(1,ceil((2175-v.xp(NECRO,'R'))/20))
 all=[]
 for r in weaponry(v)+western(v)+sw.first(v):
   for bat1 in (True,False):
    a=r.copy()
    if bat1:a.go(BAT,'T')
    a.go(EDGE,'T',HY,'T')
    if a.failed:continue
    a.heal(HFLY)
    for bat in (True,False):
     y=a.copy()
     if bat:y.go(B2,'T')
     y.go(HY2,'T')
     if y.failed or y.hp<.5:continue
     y.go((89,81),'EEE')
     if y.failed:continue
     for barrel in (True,False):
      z=y.copy()
      if barrel:z.go((93,80),'E',(93,79),'E')
      z.go(NECRO)
      if z.failed:continue
      b=c.advance(z,NECRO,'R',n)
      if b.used[NECRO,'R']:all.append(b)
 return c.best(all,NECRO,'R')

standard=sw.drive
def both(v):
    return test(v) or standard(v)
def install():
    m.burns=quick
    sw.drive=both
