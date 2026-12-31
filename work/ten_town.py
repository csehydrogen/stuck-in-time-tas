"""Offline route through the woods for five large mana potions and a sword."""
from sub_market import *
import sub_market as m
import sub_village as vj
import sub_swamp as sw
from math import ceil
class Collect(ca.Route):
    def copy(self):
        z=super().copy(); z.__class__=Collect;return z
    def step(self,key):
        if key=='T' and self.pos==(57,55):
            c.MOBS['OldManCritter']=(1000,1000,1,50,'Critter',1)
            try:super().step(key)
            finally:del c.MOBS['OldManCritter']
            if not self.failed:self.opened.add('OldManGate')
            return
        super().step(key)
class Strong(fc.Fast):
    def copy(self):
        z=super().copy();z.__class__=Strong;return z
    def step(self,k):
        p=self.pos
        super().step(k)
        if not self.failed and p==(52,58) and k=='E':self.shield=3
def gathering(v):
    out=[]
    for h in (2,3,4,5):
        for s in (3,4,5):
            z=Collect(v).go('WD'+'T'*10+'AASS')
            z.stats(b=99,h=h,s=s,order='RET').go('DSTSS')
            if z.failed:continue
            if z.mana<540:z.go('E')
            z.go('AAAATDDDD')
            if z.failed:continue
            z.go('E')
            for tail in (True,):
                y=z.copy().go('DDD')
                if tail:y.go('SSSTWWW')
                y.go('DWWESSDDDDS')
                if y.failed:continue
                if y.mana<280:y.go('E')
                y.go('WDDD'+'T'*10+'AA')
                y.stats(b=99)
                if y.failed:continue
                if y.mana<520:y.go('WWEESS')
                y.go('AAAWWWTTWWEDDDTTAAAEEWWWW')
                if not y.failed:
                    y.__class__=Strong
                    out.append(y)
    return out
def rich(v):
    actors=[]
    for z in gathering(v):
        for s in (3,4,5,6,7,8):
            y=z.copy().stats(s=s,b=99,order='ET').go((66,46),'E',(71,44),'E',MINE,'TTT', FLY,'E',(52,48),'EEE',ELDER,'EEE')
            if y.failed:continue
            for west in (True,):
                r=y.copy()
                if west:r.go((53,56),'TT',(54,53)).stats(b=99).go((52,58),'E',f.FISH,'T').go((57,60),'TE').go(ELDER)
                if r.failed:continue
                r.go('T',FLY)
                if r.failed:continue
                for heal in (False,):
                    q=r.copy().go('TE' if heal else 'EE',MINE,'E')
                    if not q.failed:actors.append(q)
    return actors
def stocks(v):
    if hasattr(v,'extras'):return v.extras
    passed=[]
    for q in rich(v):
        if q.gold<15 or q.eaten>=2 or q.heart<2:continue
        z=q.copy()
        z.go(PRIEST,'T',VILLAGERS[0],'T',CITY_ALTAR).stats(s=9,b=99,order='ET').go(VILLAGERS[1],'T',VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E',CITY_ALTAR)
        if z.failed or z.gold<102:continue
        passed.append(z)
    v.extras=better(passed,lambda r:((r.heart,r.spirit,r.eaten),r.hp*65+r.pots*650+r.mana-r.ticks*.38,r))
    return v.extras

def gear(v):
    groups=stocks(v)
    arms=[]
    for z in groups:
        for s in range(9,15):
            for h in range(max(2,z.heart),min(8,z.heart+z.pts)+1):
                r=z.copy().stats(s=s,h=h,b=99,order='ERT')
                if r.failed or r.spirit<s or r.heart<h:continue
                arms.append(r)
    arms=better(arms,lambda r:((r.heart,r.spirit),r.hp*90+r.body*220+r.pots*650+r.mana-r.ticks*.45,r))
    approved=[]
    for a in arms:
        for cart in [[MANA]*5+[SWORD],[MANA]*4+[SWORD,LIFE]]:
            z=a.copy()
            ca.buy(z,cart+[SHIELD,BOOTS])
            if not z.boots or z.failed:continue
            z.go(BEAST,'T',(94,55),'EEE',(96,55),'EE',(97,56),'EE',sw.CRIT,'T')
            if z.failed:continue
            z.go(EAST).stats(b=99).go(WOLF,'T',EAST).stats(b=99)
            if not z.failed:approved.append(z)
    return approved

def west(v):
    n=max(1,ceil((2175-v.xp(NECRO,'R'))/19))
    opts=[]
    for r in gear(v):
        for bat1 in (True,False):
            a=r.copy()
            if bat1:a.go(BAT,'T')
            a.go(sw.EDGE,'T',sw.HY,'T')
            if a.failed:continue
            a.heal(sw.HFLY)
            for bat in (True,False):
                y=a.copy()
                if bat:y.go(sw.B2,'T')
                y.go(sw.HY2,'T')
                if y.failed or y.hp<.5:continue
                y.go((89,81),'EEE')
                if y.failed:continue
                for barrel in (True,False):
                    z=y.copy()
                    if barrel:z.go((93,80),'E',(93,79),'E')
                    z.go(NECRO)
                    if z.failed:continue
                    b=c.advance(z,NECRO,'R',n)
                    if b.used[NECRO,'R']:opts.append(b)
    return c.best(opts,NECRO,'R')
def install(i=1):
    legacy=sw.drive
    def move(v):
        q=west(v)
        if not q:return legacy(v)
        if i==2:
            y=legacy(v)
            if y and not y.failed:return c.best([q,y],NECRO,'R')
        return q
    sw.drive=move
