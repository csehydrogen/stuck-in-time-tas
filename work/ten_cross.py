"""Recharge before the western return and use both rat stacks before the east gate."""
from sub_east import *
import sub_east as u
from sub_east import _prune
from ten_town import Strong
G=(64,58)
def starts(v):
    for extra in (1,0):
        for h in range(7):
            a=f.Route(v.s).run('WD'+'T'*10+'AAESS').stat(b=99,s=3,h=h,order='RET')
            a.go('DSTSSEEAAAATDDDDEDDD')
            if extra:a.go('SSSTWWW')
            a.go('DWWESSDDDDSEEWDDD'+'T'*10+'AA')
            if a.failed:continue
            for s in (5,6,7,8,9):
                q=a.copy().stat(b=99,s=s,h=h,order='ERT')
                if q.failed or q.spirit<s:continue
                z=Strong(v,q)
                z.opened.add('OldManGate')
                z.go('WWEESSAAAWWWTTWW','E',(70,50),'TT',f.MANA,'EE',ALTAR)
                if not z.failed:yield z
def feed(v,west=0):
    for z in starts(v):
        for sp in range(max(7,z.spirit),min(12,z.spirit+z.pts)+1):
            q=z.copy().stats(s=sp,b=99,order='ET').go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
            if q.failed:continue
            if west:
                q.go((53,56),'TT',(52,58),'E',(54,53)).stats(s=sp,b=99,order='ET').go(f.WEST,'EEE')
                if q.failed:continue
            q.go(FLY,'EE')
            if q.failed:continue
            for north in (0,1):
                y=q.copy()
                if north:y.go((60,50),'EE')
                y.go((71,44),'E',(79,52))
                if not y.failed:yield y
def cross(v,west=0):
    groups=_prune(feed(v,west),lambda z:(z.heart,z.spirit,z.body,z.loot['tails']),lambda z:z.bank()+min(z.hp,20)*30-z.ticks*.14)
    for a in groups:
        if a.body<8:continue
        for heal in (0,1):
            z=a.copy()
            if heal and z.hp<22:z.heal(z.pos)
            else:z.go('EEE')
            z.go((80,56),'E',(82,56),'T',(86,58),'TT')
            if z.failed:continue
            for bat in (True,False):
                x=z.copy()
                if bat:x.go(BAT,'T')
                x.go(WOLF,'T',EAST)
                if not x.failed and x.hp>.3:yield x
def reach(v,west=0):
    g=_prune(cross(v,west),lambda z:(z.heart,z.spirit,z.body+z.pts,z.loot['tails']),lambda z:z.bank()+z.hp*18-z.ticks*.1)
    for q in g:
        for b in range(max(12,q.body),min(19,q.body+q.pts)+1):
            z=q.copy().stats(b=b,s=99,order='TE')
            for tail in [False,True] if z.loot['tails']<9 else [False]:
                x=z.copy()
                if tail:x.go((96,57),'T')
                x.go((97,56),'EE',(96,55),'EE').heal((94,55)).go(BEAST,'T')
                if not x.failed and x.hp>.3:yield x
def seek(v,west=0):
    limit=max(1, ceil((2175-v.xp(SEWER,'E'))/20))
    good=[];warm=[]
    for z in _prune(reach(v,west),lambda z:(z.heart,min(9,z.loot['tails']),int(z.hp/3)),lambda z:z.bank()+z.hp*10-z.ticks*.05):
        if z.bank()>1880:good.extend(u._shops(z,limit))
        y=z.copy().go(VILLAGERS[2],PAWN,SEWER)
        if not y.failed:
            y=c.advance(y,SEWER,'E',limit)
            if y.used[SEWER,'E']:good.append(y)
        warm.append(y)
    if good:return max(good,key=lambda z:((min(limit,z.used[SEWER,'E'])+2)/(z.ticks+100),z.hp))
    if warm:return max(warm,key=lambda z:((int(z.used[BAT,'T'])+3+min(2,z.spent/8500))*1000-z.ticks))
    return u.sewer(v)
def trial(label='tb0',start=631,west=0,seed=124):
    import tas_chain_test as tt, random, time
    a=tt.load_checkpoint(start,label)
    rng=random.Random(seed);t=time.perf_counter()
    sec=0
    for i in range(24):
        v=fc.view(a)
        z=seek(v,west)
        sec+=z.ticks/60
        tt.city_xp(a,v.rows,z,lambda:round(rng.uniform(14,26)),True)
        print(i,z.body,z.heart,z.spirit,z.pos,z.used[BAT,'T'],z.used[SEWER,'E'],round(sec),round(time.perf_counter()-t,1),flush=True)
        if v.lv(SEWER,'E')>=10:break
if __name__=='__main__':
    import sys
    trial(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
