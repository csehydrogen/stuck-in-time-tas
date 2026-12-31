"""Offline two-sale test on the way to the sewer. No new combat rules."""
from eight_east import *
from ten_cross import _prune
import ten_cross
def firstsale(z):
    for visits in ((2,),(1,),(),(2,1),(2,3)):
        x=z.copy()
        for i in visits:x.go(VILLAGERS[i],'T')
        x.go(PAWN,'E',MANA)
        if x.failed or x.hp<.35 or x.bank()<245:continue
        c._shops(x,[MANA])
        if not x.failed:yield x,visits
def sales(a,visits,loan=False):
    y=c._shops(a.copy(),[MANA]*4)
    if not y.failed:yield y
    for life in [1,0] if a.gold>=12 else [0]:
        z=a.copy()
        if life:
            c._shops(z,[MANA]*max(0,z.gold//12-1)+[c.LIFE])
        else:c._shops(z,[MANA]*5)
        if z.failed:continue
        for order in ((3,2,1),(1,),(2,3),(3,),(1,2,3)):
            ids=[t for t in order if t not in visits]
            if not ids:continue
            if not life and z.hp<len(ids)*2.5:continue
            r=z.copy()
            for i in ids:r.go(VILLAGERS[i],'T')
            if not r.failed and loan and life and len(ids)==2:
                need=12*(5-r.used[MANA,'E'])-r.gold-15*r.loot['hats']
                if 1<=need<=7:
                    u=r.copy().go('R'*need,PAWN,'E',MANA)
                    c._shops(u,[MANA]*4)
                    if not u.failed and u.hp>.35:yield u
            r.go(PAWN,'E',MANA)
            if r.failed or r.hp<.35:continue
            c._shops(r,[MANA]*4)
            if not r.failed:yield r
def sewer(v,mode=1):
    limit=max(1,ceil((2175-v.xp(SEWER,'E'))/20))
    opts=[];cold=[]
    hot={}
    for y in _prune(reach(v),lambda z:(z.heart,min(9,z.loot['tails']),int(z.hp/2)),lambda z:z.bank()+z.hp*10-z.ticks*.05):
        if y.bank()>1810:
            for z,vis in firstsale(y):
                k=z.heart,vis,int(z.hp//3),z.gold//12,z.spirit
                if k not in hot or z.bank()>hot[k][0].bank():hot[k]=z,vis
        a=y.copy().go(VILLAGERS[2],PAWN,SEWER)
        if not a.failed:
            a=c.advance(a,SEWER,'E',limit)
            if a.used[SEWER,'E']:opts.append(a)
        cold.append(a)
    for z,vis in hot.values():
        for q in sales(z,vis,mode>=2):
            t=q.go(CITY_ALTAR).stats(h=99)
            if t.failed:continue
            f1=c.advance(t,SEWER,'E',limit)
            if f1.used[SEWER,'E'] and f1.hp>.35:opts.append(f1)
    if opts:
        def quality(z):
            n=z.used[SEWER,'E']
            target=limit-1
            # A short trip wins when it alone suffices. Avoid a nearly empty fifth trip.
            if mode>1:
                return (int(n>=target),(-z.ticks if n>=target else (n+2)/(z.ticks+125)**.45),z.hp)
            return (0,(min(limit,n)+2)/(z.ticks+125),z.hp)
        return max(opts,key=quality)
    if cold:return max(cold,key=lambda z:(int(z.used[BAT,'T'])+3+min(2,z.spent/8500))*1000-z.ticks)
    return ten_cross.seek(v)
if __name__=='__main__':test(sys.argv[1],int(sys.argv[2]),policy=lambda v:sewer(v,int(sys.argv[3]) if len(sys.argv)>3 else 1))
