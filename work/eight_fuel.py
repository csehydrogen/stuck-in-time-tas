"""Preserve barrels through the first beast fight; concentrate spending near the east altar."""
from eight_east import *
from ten_cross import _prune
import eight_east as old
def pack(v):
    for x in starts(v):
        for sp in range(max(5,x.spirit),min(x.spirit+x.pts,10)+1):
            z=x.copy().stats(s=sp,b=99,order='ET')
            if z.body<7:continue
            for chest in (True,False):
                a=z.copy().go((66,46),'E')
                if chest:a.go(C,'E')
                a.go(MINE,'TTT',FLY,'E',P,'EEE',ELDER,'EEE')
                if a.failed:continue
                for route in ('','old','left','top','west','leftold','westold'):
                    b=a.copy()
                    if 'old' in route:b.go('T')
                    if b.failed:continue
                    if 'left' in route:b.go(f.WEST,'EEE')
                    if 'west' in route:b.go((53,56),'TT',(52,58),'E',(54,53)).stats(b=99).go(f.WEST,'EEE')
                    if route=='top':b.go((60,50),'EE')
                    b.go(FLY,'EE')
                    if b.failed:continue
                    if b.pts:b.go(ALTAR).stats(b=99)
                    if not chest:b.go(C,'E')
                    b.go(J)
                    if not b.failed:yield b
def arriving(v):
    for q in _prune(pack(v),lambda z:(z.heart,z.spirit,z.body,z.gold,z.shield),lambda z:z.bank()+z.hp*20-z.ticks*.1):
        for full in (False,True):
            a=q.copy()
            if full:a.heal(J)
            else:a.go('EEE')
            a.go((80,56),'E',(82,56),'T',(86,58),'TT')
            if a.failed:continue
            for bat in (0,1):
                y=a.copy()
                if bat:y.go(BAT,'T')
                y.go(WOLF,'T',EAST)
                if not y.failed and y.hp>.1:yield y
def gate(v):
    pool=_prune(arriving(v),lambda z:(z.heart,z.body+z.pts,z.gold,z.used[BAT,'T'],int(z.hp//4)),lambda z:z.bank()+z.hp*35-z.ticks*.11)
    for x in pool:
        for b in range(max(x.body,12),min(19,x.body+x.pts)+1):
            q=x.copy().stats(b=b,s=99,order='TE')
            if q.failed:continue
            for r in (False,True):
                y=q.copy()
                if r:y.go((96,57),'T')
                y.go((97,56),'EE',(96,55),'EE',(94,55))
                if y.failed:continue
                y.heal((94,55))
                y.go(BEAST,'T')
                if not y.failed and y.hp>.1:yield y
def select(v):
    opts=[];cold=[]
    limit=max(1,ceil((2175-v.xp(SEWER,'E'))/20))
    for z in _prune(gate(v),lambda z:(z.heart,z.gold,int(z.hp/3),int(z.loot['tails']>=9)),lambda z:z.bank()+z.hp*10-z.ticks*.09):
        if z.bank()>1810:opts.extend(u._shops(z,limit))
        if z.gold:opts.extend(shop(z,limit))
        if not opts:
            x=z.copy().go(VILLAGERS[2],PAWN,SEWER)
            cold.append((z.bank()+200*z.used[BAT,'T']-x.ticks*.26,x))
    if opts:return max(opts,key=lambda z:(min(limit,z.used[SEWER,'E'])+2)/(z.ticks+125))
    if cold:return max(cold,key=lambda args:args[0])[1]
    return seek(v)
if __name__=='__main__':test(sys.argv[1],int(sys.argv[2]),policy=select)
