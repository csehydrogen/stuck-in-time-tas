"""Offline training comparison for the eastern road to the Chancellor's Assassin."""
from sub_castle_runway import (Route, c, fc, A, CH, ALTAR, MINE, VILLAGERS, PAWN,
                               CITY_ALTAR, MANA, SHIELD, SWORD, LIFE, buy, sim)
import sub_castle_runway as old
from math import ceil
from random import Random

def setup(v,h,s,n=10,short=False,wh=0,later=False):
    z=Route(v).go('WD'+'T'*10+'AASS')
    z.stats(b=99,h=h,s=(min(3,s) if later else s),order='RET').go('DSTSS')
    if z.failed or z.heart!=h:return
    if z.mana<350:z.go('E')
    z.go('D'*11+'T'*n+'AA')
    if z.failed:return
    z.stats(b=99,s=s,order='ET')
    if z.mana<265:z.go('WWEESS')
    z.go('AAAWWWTTWW')
    if not short:z.go('DDDTTAAA')
    if z.failed:return
    z.go('E'*min(3,max(0,ceil((z.mx-125-z.mana)/445)))).go('WWWW')
    z.stats(h=wh,b=99,order='RT')
    if not z.failed:return z

def market(z,barrel=True,mode=0):
    z=z.copy()
    if barrel:z.go((66,46),'E')
    z.go(MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
    z.stats(b=99)
    if mode!=2:z.go(VILLAGERS[1],'T')
    if mode==1:z.go(CITY_ALTAR).stats(h=99)
    z.go(PAWN,'E',MANA)
    if not z.failed:return z

def attack(v,short=True,first=True):
    for h in (0,1,2,3):
        for s in (3,4,5,6,7):
            for n in (10,9):
                for cut in ((False,True) if short else (False,)):
                    z=setup(v,h,s,n,cut)
                    if not z:continue
                    for mode in ((0,2) if n==9 and first and not cut else (0,)):
                        q=market(z,True,mode)
                        if not q:continue
                        for cart in ([MANA,SWORD],[MANA,MANA,SWORD]):
                            y=buy(q.copy(),cart)
                            if not y.failed and y.sword:
                                y.go(A,'T')
                                if not y.failed and y.hp>.05:yield y

def road(z):
    # Each barrel must be left before crossing experience is credited.
    z.go((92,31),'WWW')
    if z.failed:return
    for _ in range(25):
        for k in 'SSSADWWW':
            q=z.copy().go(k)
            if q.failed or q.bank()<25:return z
            z=q
    return z

def train(v,mode=0):
    best=None
    for s in ((3,4,5) if mode==3 else (4,5,6,7)):
        for h in ((4,5,6,7,8) if mode==3 else (3,4,5,6,7)):
            if h+s>12:continue
            for n in (10,9):
                z=setup(v,h,s,n,wh=11,later=mode>=2)
                if not z:continue
                for job in ((0,1) if mode else (0,)):
                    q=market(z,True,job)
                    if not q or q.hp<=.5:continue
                    for equip in (True,False):
                        x=q.copy()
                        if v.lv(MANA,'R')<10:x.go('R')
                        x=buy(x,[MANA,MANA,SWORD] if equip else [MANA]*3)
                        if equip and not x.sword:continue
                        if not equip and x.big<2:continue
                        if v.lv(SWORD,'R')<10:x.go(SWORD,'R')
                        if v.lv(SHIELD,'R')<10:x.go(SHIELD,'R')
                        if x.failed:continue
                        y=road(x)
                        if not y:continue
                        turns=sum(y.used[p,'C']+2*bool(y.used[p,'C']) for p in [(91,31),*( (92,k) for k in range(28,32))])
                        if mode==3:turns=15+.4*(turns-15)
                        score=(turns+3*y.used[MANA,'R']+2*y.used[SWORD,'R']+y.used[SWORD,'E']*(6 if v.lv(SWORD,'E')<11 else 3 if mode==3 else 2))/(y.ticks+150)
                        if not best or score>best[0]:best=score,y
    return best[1] if best else old.train(v)

def simple(v,mode=2):
    if v.lv(CH,'T') or v.lv(A,'T')>=8:return old.simple(v)
    if v.lv((92,31),'C')>=7:
        z=min(attack(v),key=lambda z:z.ticks,default=None)
        if z:
            if v.xp(A,'T'):
                y,kind=old.simple(v)
                if kind not in ('Boxes','Assassin') or kind=='Assassin' and y.ticks<z.ticks:return y,kind
            return z,'Assassin'
    return train(v,mode),'Boxes'

def demo(mode=0, seed=124, start=801, label='o0', trace=20):
    a=sim.load_checkpoint(start,label)
    rng=Random(seed)
    roll=lambda:round(rng.uniform(14,26))
    elapsed=0
    for i in range(125):
        v=fc.view(a)
        if mode==-1:
            if v.lv((92,31),'C')<12:z,k=old.train(v),'Boxes'
            else:z,k=old.simple(v)
        else:z,k=simple(v,mode)
        assert z and not z.failed
        if k!='Boxes' or (trace and i%trace==0):
            print(mode,seed,i,k,round(elapsed,1),round(z.ticks/60,1),z.body,z.spirit,z.heart,round(z.hp,1),round(z.bank()),z.arrival,
                  [v.lv(p,k) for p,k in ((MANA,'R'),(SWORD,'R'),(SWORD,'E'),((92,31),'C'),((91,31),'C'),(MINE,'E'))],flush=True)
        elapsed+=z.ticks/60
        if k!='Boxes':return a,z,elapsed
        sim.city_xp(a,v.rows,z,roll,True)
    raise RuntimeError('no Assassin route in 125 training attempts')

def goal(v,variant=0,training=2):
    """Try preserving enough MP for a follow-up loop before starting the attack."""
    if v.xp(CH,'T') or v.lv(A,'T')>=8:return old.simple(v)
    if v.lv((92,31),'C')<10:return train(v,training),'Boxes'
    if variant in (1,2,3):
        if not v.xp(A,'T') and v.lv((92,31),'C')<14+variant:return train(v,training),'Boxes'
    good=list(attack(v))
    if good:
        if any(q.bank()>2100 for q in good):
            y,k=old.simple(v)
            if k!='Assassin' and k!='Boxes':return y,k
            if k=='Assassin':good.append(y)
        z=min(good,key=lambda q:q.ticks)
        if variant in (4,5,6) and z.heart<variant-3:return train(v,training),'Boxes'
        if variant==7 and not any(q.used[VILLAGERS[1],'T'] and q.used[(70,50),'T'] for q in good):
            return train(v,training),'Boxes'
        if variant==8:
            alt=[q for q in good if q.used[VILLAGERS[1],'T']]
            if not alt:return train(v,training),'Boxes'
            z=min(alt,key=lambda q:q.ticks)
        if variant==9:
            alt=[q for q in good if q.used[VILLAGERS[1],'T'] and q.used[(70,50),'T']]
            if not alt:return train(v,training),'Boxes'
            z=min(alt,key=lambda q:q.ticks)
        return z,'Assassin'
    return train(v,training),'Boxes'

def compare(variants=range(10),seed=124):
    from copy import deepcopy
    a=sim.load_checkpoint(801,'o0')
    rng=Random(seed)
    roll=lambda:round(rng.uniform(14,26))
    now=0
    for i in range(44):
        v=fc.view(a);z=train(v,2)
        sim.city_xp(a,v.rows,z,roll,True)
        now+=z.ticks/60
    start=rng.getstate()
    for var in variants:
        snap=deepcopy(a)
        rng.setstate(start)
        elapsed=now
        first=None
        for i in range(44,99):
            v=fc.view(snap)
            z,k=goal(v,var)
            if k=='Chancellor':
                print(var,i,first,round(elapsed,1),z.heart,round(z.ticks/60,1),flush=True)
                break
            if k=='Assassin' and not first:first=(i,round(elapsed,1))
            sim.city_xp(snap,v.rows,z,roll,True)
            elapsed+=z.ticks/60


def fast(v):
    '''Minimize combined road and Assassin time ahead of the Chancellor.'''
    return goal(v,7,3)
