"""Consider taking fewer ups at the forge and placing Heart earlier."""
from sub_castle_runway import *
import sub_castle_runway as u
import sub_castle_gold as gold
def options(v,raw):
    f=v.lv(CH,'T')
    chosen=[]
    for z in raw:
        if z.hp<=.1 or z.failed or z.sword<.8:continue
        for n in range(1,5):
            if n>1:z=z.copy().go('T')
            if z.failed or z.bank()<570:break
            if z.hp<.1:continue
            y=z.copy().go(VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E')
            if y.failed or y.hp<=.1:continue
            chosen.append(y)
    best={}
    for z in chosen:
        key=(z.heart,z.shield==7,z.gold//10)
        score=300*z.hp+min(z.bank(),3000)*.75+z.spirit*80-1.1*z.ticks
        if key not in best or score>best[key][0]:best[key]=(score,z)
    out=[]
    for score,z in sorted(best.values(),key=lambda x:-x[0])[:12]:
        for n in (0,1,2):
            if n==0 and z.bank()<1550:continue
            if n>1 and z.bank()>1800:continue
            y=buy(z.copy(),[MANA]*n)
            if y.failed:continue
            for heals in range(1,5):
                if y.gold<12:break
                y.go(LIFE,'E')
                if y.failed:break
                q=y.copy()
                if q.shield<7:q=buy(q,[SHIELD])
                if q.failed or q.shield<7:continue
                q.go(CITY_ALTAR)
                if q.failed:continue
                out.append(q)
    return out
def fast(v,raw):
    f=v.lv(CH,'T')
    opts=options(v,raw)
    best=(0,None)
    for z in opts:
        for h in range(z.heart,min(13,z.heart+z.pts+1)):
            y=z.copy().stats(h=h,b=99,order='RT')
            for forge in range(0,min(y.gold//5+1,5)):
                if forge:
                    if y.gold<5+y.forge:break
                    y.go(SMITH,'E')
                if y.failed:break
                for priest in (True,False):
                    if not priest and y.bank()<1950:continue
                    q=y.copy()
                    if priest:q.go(PRIEST,'T')
                    if q.failed:continue
                    q.go(CH)
                    if q.failed:continue
                    for n in range(1,6):
                        q.go('T')
                        if q.failed:break
                        rate=(2+n+min(1,int(priest))*.07)/(q.ticks+130)
                        if rate>best[0]:best=(rate,q.copy())
    return best[1]

def simple(v):
    f=v.lv(CH,'T')
    if f>=10 or v.lv(A,'T')<1:return u.simple(v)
    raw=[z for z in candidates(v) if not z.failed]
    if not raw:return u.simple(v)
    raw+=list(shielded(v))
    z=fast(v,raw)
    if not z:return u.simple(v)
    if v.lv(CH,'R')<11 and z.heart>=3:
        z.__class__=gold.GoldRoute
        for _ in range(10):
            x=z.copy().go('R')
            if x.failed or x.mana<20:break
            z=x
    elif z.heart>=3 and z.bank()>=730:
        q=z.copy().go(ALT)
        if not q.failed:
            z=q
            for _ in range(min(5,z.pts)):
                x=z.copy().go('T')
                if x.failed:break
                z=x
    return z,'Chancellor'
