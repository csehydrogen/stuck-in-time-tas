"""In-memory optimizer for the first city approach."""
from ten_cross import *
from ten_cross import _prune
from math import ceil
import tas_chain_test as tt,sys,random,time
A=(70,55);C=(71,44);P=(52,48);L=(60,50);J=(79,52);KEY=(57,55);M=f.MANA;U=(70,50)
def start(v):
    for h in range(7):
        s=2 if v.skills['SpiritControl']>=2 else 3
        y=f.Route(v.s).run('WD'+'T'*10+'AAESS').stat(b=99,h=h,s=s,order='RET').go('DSTSSEEAAAATDDDDEDDD')
        if y.failed:continue
        for det in (1,0):
            a=y.copy()
            if det:a.go('SSSTWWW')
            a.go('DWWESSDDDDSEEWDDD'+'T'*10+'AA')
            if a.failed:continue
            for sp in (4,5,6,7,8):
                a1=a.copy().stat(b=99,s=sp,order='ET')
                if a1.failed:continue
                z=Strong(v,a1)
                z.opened.add('OldManGate')
                z.go('WWEESSAAAWWWTTWW')
                if z.failed:continue
                for cnt in (1,0):
                    q=z.copy().go('E'*cnt,U,'TT')
                    if q.failed:continue
                    for keep in (0,2):
                        t=q.copy().go(M,'E'*max(0,3-cnt-keep),ALTAR)
                        if not t.failed and t.hp>.1:yield t
def choose(ys,scale=1):
    return _prune(ys,lambda z:(z.heart,z.spirit,z.body+z.pts,z.used[M,'E'],z.gold),lambda z:z.bank()+z.hp*26-z.ticks*.09)
def feed2(v):
    for q in choose(start(v)):
        for sp in range(max(5,q.spirit),min(q.pts+q.spirit,11)+1):
            x=q.copy().stats(s=sp,b=99,order='ET')
            if x.body<7:continue
            x.go((66,46),'E')
            for sw in (0,1):
                a=x.copy()
                if sw:a.go(C,'E')
                a.go(MINE,'TTT',FLY)
                if a.failed:continue
                for nf in (1,2):
                    y=a.copy().go('E'*nf,P,'EEE',ELDER,'EEE')
                    if y.failed:continue
                    for old in (0,1):
                        r=y.copy()
                        if old:r.go('T')
                        if r.failed:continue
                        r.go(FLY,'E'*(3-nf))
                        if r.failed:continue
                        yield r
def supply(v):
    best=_prune(feed2(v),lambda z:(z.heart,z.spirit,z.body+z.pts,z.used[M,'E'],z.gold,z.sword),lambda z:z.bank()+z.hp*25-z.ticks*.1)
    for x in best:
        z=x.copy()
        if z.used[M,'E']==3:
            if z.gold:z.go(ALTAR).stats(b=99)
            if z.sword<.5:z.go(C,'E')
            z.go(J)
        else:
            z.go(L,'EE',M,'E'*(3-z.used[M,'E']))
            if z.gold:z.go(ALTAR).stats(b=99)
            if z.sword<.5:z.go(C,'E')
            z.go(J)
        if not z.failed:yield z
def first(v):
    src=_prune(supply(v), lambda z:(z.heart,z.spirit,z.body+z.pts,z.gold),lambda z:z.bank()+z.hp*10-z.ticks*.06)
    for z in src:
        for heal in (True,False):
            q=z.copy()
            if heal:q.heal(J)
            else:q.go('EEE')
            q.go((80,56),'E',(82,56),'T',(86,58),'TT')
            if q.failed:continue
            for bat in (True,False):
                w=q.copy()
                if bat:w.go(BAT,'T')
                w.go(WOLF,'T',EAST)
                if not w.failed and w.hp>.1:yield w
def reached(v):
    src=_prune(first(v), lambda z:(z.heart,z.body+z.pts,z.gold,z.used[BAT,'T']),lambda z:z.bank()+z.hp*20-z.ticks*.13)
    for x in src:
        for b in range(max(12,x.body),min(19,x.body+x.pts)+1):
            y=x.copy().stats(b=b,s=99,order='TE')
            for tail in ([0,1] if y.loot['tails']==8 else [0]):
                z=y.copy()
                if tail:z.go((96,57),'T')
                z.go((97,56),'EE',(96,55),'EE').heal((94,55)).go(BEAST,'T')
                if not z.failed and z.hp>.15:yield z
def shop(z,limit):
    if z.bank()<(1270 if z.gold else 1660):return
    if z.gold:
        z=z.copy().go(MANA,'E')
        if z.failed:return
    for n in range(4):
        y=z.copy()
        for p in (VILLAGERS[2],VILLAGERS[3],VILLAGERS[1])[:n]:
            y.go(p,'T')
        if y.failed or y.hp<.1:break
        y.go(PAWN,'E',MANA)
        if y.failed:continue
        c._shops(y,[MANA]*(5-y.used[MANA,'E']))
        y.go(CITY_ALTAR).stats(h=99)
        if y.failed:continue
        q=c.advance(y,SEWER,'E',limit)
        if q.used[SEWER,'E']:yield q
def pick(v):
    opts=[];cold=[]
    limit=max(1,ceil((2175-v.xp(SEWER,'E'))/20))
    for z in _prune(reached(v),lambda z:(z.heart,z.gold,int(z.hp/3),int(z.loot['tails']>=9)),lambda z:z.bank()+z.hp*10-z.ticks*.09):
        opts.extend(shop(z,limit))
        if not opts:
            x=z.copy().go(VILLAGERS[2],PAWN,SEWER)
            cold.append((z.bank()+200*z.used[BAT,'T']-x.ticks*.26,x))
    if opts:return max(opts,key=lambda z:(min(limit,z.used[SEWER,'E'])+2)/(z.ticks+125))
    if cold:return max(cold,key=lambda args:args[0])[1]
    return seek(v)
def test(label,n,change=(),policy=pick,seed=124):
    a=tt.load_checkpoint(n,label);r=random.Random(seed)
    for k,x in change:a['SkillsData']['Skills'][k]['Lvl']=x
    secs=0;t=time.perf_counter()
    for i in range(40):
        v=fc.view(a);z=policy(v)
        if not z:break
        tt.city_xp(a,v.rows,z,lambda:round(r.uniform(14,26)),True)
        secs+=z.ticks/60
        print(i,z.body,z.spirit,z.heart,z.pos,z.failed,int(z.hp),z.used[ELDER,'T'],z.used[BAT,'T'],z.used[SEWER,'E'],round(secs),round(time.perf_counter()-t,1),flush=True)
        if v.lv(SEWER,'E')>=10:break
if __name__=='__main__':
    test(sys.argv[1],int(sys.argv[2]),[('SpiritControl',int(sys.argv[3]))] if sys.argv[3:] else [])
