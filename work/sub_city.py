"""Offline search for the middle section. No calls to the live game."""
from rapid_city import *
import rapid_city as t, leap_town as lt
from math import ceil
import rapid_castle as ca
import tas_chain_test as tt
def train(v,goal=0):
    talk=v.lv(SAMURAI,'R')<12
    xp=v.a['SkillsData']['Skills']['DefenseEfficiency']['Xp']
    n=ceil((2790-v.xp(SAMURAI,'R'))/20) if talk else ceil((f.skillxp(goal)-f.skillxp(v.skills['DefenseEfficiency'])-xp)/50)
    k='R' if talk else 'E'
    opts=[]
    for base in (fc.prefixes(v) if talk else c.prefixes(v)):
        if not talk and base.sword<.5:continue
        for s in (4,6,8):
            r=fc._fast(base).stats(h=99,s=s,b=99,order='ER' if talk else 'ET').go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
            if r.failed:continue
            if not talk:r.go('T',FLY,'TE',ALTAR).stats(b=99)
            else:r.go(FLY,'EE')
            r.go((57,60),'EE',(59,68),'EEE',SAMURAI)
            if r.failed:continue
            z=c.advance(r,SAMURAI,k,min(n,90 if talk else r.gold))
            if z.used[SAMURAI,k] and z.hp>.4:opts.append(z)
    return c.best(opts,SAMURAI,k)

def reach(v,do_bat=True):
    for r in provision(v):
        if r.failed or r.sword<.5 or r.gold:continue
        r.go((79,52),'EEE',(80,56),'E',(82,56),'T',(86,58),'TT')
        if r.failed:continue
        for bat in (False,True) if do_bat else (False,):
            z=r.copy()
            if bat:z.go(BAT,'T')
            z.go(WOLF,'T',EAST)
            if z.failed:continue
            for b in range(max(12,z.body),min(18,z.pts+z.body)+1):
                y=z.copy().stats(b=b,s=99,order='TE')
                y.go((97,56),'EE',(96,55),'EE')
                if y.failed:continue
                if y.hp<22+2*v.skills['MaxHealth']:y.heal((94,55))
                else:y.go((94,55),'EEE')
                y.go(BEAST,'T')
                if not y.failed and y.hp>=.75:yield y

def east_sewer(v):
    limit=max(1,ceil((2175-v.xp(SEWER,'E'))/20))
    opts=[]
    for z in reach(v):
        y=z.copy().go(SEWER)
        if not y.failed:y=c.advance(y,SEWER,'E',limit)
        y.checkpoint=z.bank()-.3*z.ticks
        opts.append(y)
        if z.bank()<1400:continue
        for m in (False,True):
            q=z.copy()
            if m:q.go(VILLAGERS[2],'T')
            q.go(PAWN,'E',MANA)
            if q.failed or q.hp<.5:continue
            c._shops(q,[MANA]*4)
            if q.failed:continue
            if q.hp>4 and q.bank()>1400:
                x=q.copy().go(VILLAGERS[1],'T',PAWN,'E',MANA)
                if x.hp>.8 and not x.failed:
                    c._shops(x,[MANA]*2)
                    x.go(CITY_ALTAR).stats(h=99)
                    opts.append(c.advance(x,SEWER,'E',limit))
            q.go(CITY_ALTAR).stats(h=99)
            opts.append(c.advance(q,SEWER,'E',limit))
    if not opts:return t.sewer(v)
    good=[z for z in opts if z.used[SEWER,'E']]
    if good:return c.best(good,SEWER,'E')
    return max(opts,key=lambda z:z.checkpoint)

class Policy:
    def __init__(self,med=1,defense=8,mk=4,pa=2,early=0,east=1):
        self.med=med;self.defense=defense;self.mk=mk;self.pa=pa;self.early=early;self.east=east
    def play(self,v,villager=8,early=True):
        s=v.skills
        if s['GhostVision']:return ghost(v),'Ghost'
        if v.lv(SEWER,'E')<10:
            if s['PotionAffinity']<self.pa:
                z=fc.potions(v)
                if z:return z,'Potions'
            if self.med and v.lv(SAMURAI,'R')<12 or s['DefenseEfficiency']<self.early:
                z=train(v,self.early)
                if z:return z,'Samurai'
            return (east_sewer(v) if self.east else t.sewer(v)),'East'
        mk=s['ManaKill']
        if mk<1:return lt.talk(v,CAPORAL,10),'Caporal'
        if v.lv(SMITH,'R')<10:return lt.talk(v,SMITH,10),'Forge'
        if mk<min(self.mk,3):return lt.talk(v,CAPORAL,[10,21,31][mk]),('Caporal' if mk<2 else 'Mana3')
        if s['MaxHealth']<1:return lt.talk(v,PRIEST,7),'Priest'
        if (self.defense>self.early or villager>0) and v.lv(SEWER,'E')<20:
            return fc._speak(v,SEWER,20,'E'),'Return sewer'
        if s['VillagerAffinity']<villager:
            extra=t.town(v)
            y=t.burn(v,extra)
            if not y or y.ticks>65*60:y=t.burn(v,extra+[z for z in fc._town(v) if z.hp>.65]) or y
            if y:return y,'Town'
        if s['DefenseEfficiency']<self.defense:
            extra=t.town(v)
            z=fc._defense(v,extra or fc._defstart(v),self.defense)
            if z:return z,'Samurai'
        if v.lv(SMITH,'R')<15:return lt.talk(v,SMITH,15),'Forge'
        if mk<self.mk:return lt.talk(v,CAPORAL,[10,21,31,41,52][mk]),'Mana3'
        pop=fc._town(v)
        y=t.swamp(v,pop)
        if y and y.used[NECRO,'R']>=15:return y,'Swamp'
        z=fc._swamp(v,pop)
        if y and z:
            if y.used[NECRO,'R'] or z.used[NECRO,'R']:return c.best([y,z],NECRO,'R'),'Swamp'
            if y.used[(79,74),'T']>=z.used[(79,74),'T'] and y.ticks<z.ticks:return y,'Swamp'
        return z or y,'Swamp'
