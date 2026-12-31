"""Reorder the sword, traded potions and refills to reduce mandatory east gate power."""
import wild_gate as g
from wild_gate import *
from ten_cross import _prune
def supply(v):
    starters=_prune(g.heads(v),lambda z:(z.heart,z.spirit,z.body+z.pts,z.shield,z.sword),lambda z:z.hp*65+z.mana-z.ticks*.05)
    for x in starters:
        if x.heart>1 or x.spirit+x.body+x.pts<17:continue
        for sp in range(max(6,x.spirit),min(12,x.spirit+x.pts)+1):
            a=x.copy().stats(s=sp,b=99,order='ET').go((66,46),'E')
            if a.body<8:continue
            for weapon in (1,0):
                b=a.copy()
                if weapon:b.go(C,'E')
                b.go(MINE,'TTT',FLY)
                if b.failed:continue
                for many in [0,1]:
                    t=b.copy().go('E'*many,P,'EEE',ELDER,'EEE')
                    if t.failed:continue
                    for old in ([1,0] if weapon else [0]):
                        q=t.copy()
                        if old:q.go('T')
                        if q.failed:continue
                        q.go(FLY,'E'*(3-many))
                        if not q.failed:yield q
def chosen(v):
    best=_prune(supply(v),lambda z:(z.heart,z.spirit,z.body+z.pts,z.shield,z.gold,z.sword),lambda z:z.bank()+min(z.hp,17)*36-z.ticks*.09)
    for q in best:
        for extra in ('','TE','ET') if q.pts else ('',):
            z=q.copy()
            if extra:z.go(ALTAR).stats(b=99,s=99,order=extra)
            if z.sword<.5:z.go(C,'E')
            z.go(J)
            if not z.failed:yield z
def reach(v):
    orig=g.gather
    g.gather=chosen
    try:
        yield from g.crossed(v)
    finally:g.gather=orig
def pick(v):
    base=neo_east.sewer(v,2)
    if base.used[SEWER,'E']:return base
    opts=[]
    n=max(1,ceil((2175-v.xp(SEWER,'E'))/20))
    for z in _prune(reach(v),lambda z:(z.heart,z.gold,z.shield,z.loot['tails']>=9,int(z.hp/2)),lambda z:z.bank()+z.hp*10-z.ticks*.05):
        if z.bank()<1980:continue
        if z.gold:opts.extend(shop(z,n))
        for x,vis in neo_east.firstsale(z):
            for a in neo_east.sales(x,vis,True):
                q=a.go(CITY_ALTAR).stats(h=99)
                if q.failed:continue
                q=c.advance(q,SEWER,'E',n)
                if q.used[SEWER,'E'] and q.hp>.35:opts.append(q)
    return max(opts,key=lambda z:(z.used[SEWER,'E']+2)/(z.ticks+70),default=base)
if __name__=='__main__':
    test(sys.argv[1],int(sys.argv[2]),policy=pick)
