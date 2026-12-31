"""Swamp route optimizer. Screen loadout height, level-ups and refill order."""
from sub_market import better
from sub_city import *
HY=(83,71)
HY2=(79,74)
EDGE=(88,70)
B2=(79,68)
HFLY=(82,72)
CRIT=(96,57)
def first(v):
    a=fc._town(v)
    groups=[]
    for z in a:
        if z.failed or z.hp<1 or z.eaten>=2 or z.gold<3 or z.sword<.5:continue
        r=z.copy().go(PAWN,'E',CITY_ALTAR)
        if r.failed or r.gold<66:continue
        groups.append(r)
    groups=better(groups,lambda r:((r.heart,r.spirit),r.hp*120+r.pots*650+r.mana-r.ticks*.7,r))
    arms=[]
    for z in groups:
        for s in range(7,15):
            for h in range(max(2,z.heart),min(10,z.heart+z.pts)+1):
                r=z.copy().stats(s=s,h=h,b=99,order='ERT')
                if r.failed or r.spirit<s or r.heart<h:continue
                arms.append(r)
    arms=better(arms,lambda r:((r.heart,r.spirit),r.hp*130+r.body*220+r.pots*650+r.mana-r.ticks*.55,r))
    approved=[]
    for a in arms:
        for priest in [True,False]:
            b=a.copy()
            if priest:b.go(PRIEST,'T',CITY_ALTAR).stats(b=99)
            if b.failed:continue
            for cart in [[MANA,MANA,MANA],[MANA,MANA,SWORD],[MANA,MANA,LIFE]]:
                z=b.copy()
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

def score(z):
    return z.mana+z.big*z.mx*.895 + min(z.hp,25)*104 + z.atk()*235 - z.ticks*.13

def drive(v):
    n=max(1,ceil((2175-v.xp(NECRO,'R'))/20))
    passed=[]
    partial=[]
    for z in first(v):
        y=z.copy().go(BAT,'T',EDGE,'T',HY,'T')
        if y.failed:
            if y.failed=='mana':partial.append(y)
            continue
        y.heal(HFLY)
        if y.failed:continue
        for bat in (True,False):
            w=y.copy()
            if bat:w.go(B2,'T')
            w.go(HY2,'T')
            if w.failed:
                if w.failed=='mana':partial.append(w)
                continue
            if w.hp<.6:continue
            w.go((89,81),'EEE',NECRO)
            if w.failed:partial.append(w);continue
            passed.append(w)
    if not passed:
        if partial:
            def mark(z):
                pts=sum(1 for (p,k),m in z.used.items() if m and k=='C' and p[1]>=70)
                return ((z.used[HY,'T']+z.used[HY2,'T'])*14+pts+4*z.used[B2,'T']+4)/(z.ticks+120)
            return max(partial,key=mark)
        return None
    ans=[c.advance(r,NECRO,'R',n) for r in better(passed,lambda z:(z.heart,z.mana+z.big*z.mx*.895-.05*z.ticks,z))]
    return c.best(ans,NECRO,'R')
if __name__=='__main__':
    import sys,time,random
    for label in sys.argv[1:]:
        tag,idx=label.split('.');a=tt.load_checkpoint(int(idx),tag)
        r=random.Random(124)
        b=time.perf_counter()
        seconds=0
        for j in range(20):
            v=fc.view(a)
            z=drive(v)
            if not z:print('none');break
            seconds+=z.ticks/60
            print(label,j,z.pos,z.failed,round(z.hp,1),z.heart,z.body,z.spirit,z.sword,z.used[NECRO,'R'],round(z.ticks/60),int(seconds),round(time.perf_counter()-b,1),flush=True)
            tt.city_xp(a,v.rows,z,lambda:round(r.uniform(14,26)),True)
            if a['SkillsData']['Skills']['GhostVision']['Lvl']:break
