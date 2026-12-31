"""In-memory test of western pickups ahead of the second nest. No state editing."""
from eight_east import *
from ten_cross import _prune
from fast_forest import Trial
import ten_cross,neo_east
W=f.WEST;S=f.SOUTH;SH=(52,58);Q=(54,53);TW=(53,56);F=(57,60)
def left(v):
    for h in range(5):
        for sp in (3,4,5,6):
            x=Trial(v.s).run('WD'+'T'*10+'AAESS').stat(b=99,s=sp,h=h,order='RET').run('DSTSSEEAAAAT')
            if x.failed:continue
            for shield in (0,1,2):
                for m in (1,2,3):
                    r=x.copy().go(W,'E'*m)
                    if shield==1:r.go(SH,'E')
                    r.go(TW,'TT')
                    if not shield:r.go(SH,'E')
                    if r.failed:continue
                    r.go(Q)
                    if r.failed:continue
                    for pace in [(0,sp),(0,sp+1),(h+1,sp)]:
                        a=r.copy().stat(b=99,s=pace[1],h=pace[0],order='RET').go(W,'E'*(3-m),S,'E')
                        if not a.failed:yield a
            x.go('DDDDE')
            if not x.failed:yield x
def second(v):
    for x in _prune(left(v),lambda z:(z.heart,z.body,z.spirit,z.shield),lambda z:z.hp*40+z.mana-z.ticks*.3):
        for extra in (0,1):
            y=x.copy().go('DDD')
            if extra:y.go('SSSTWWW')
            if y.failed:continue
            for wood in (1,0):
                a=y.copy().go('DWWESSDS' if wood else 'DDS')
                if a.failed:continue
                assert a.pos==f.FIRE
                for n in [0,5,10]:
                    w=a.copy().go('E'*n+'DDDEEWD')
                    if w.failed:continue
                    w.go('DD'+'T'*10+'AA')
                    if not w.failed:yield w
def heads(v):
    pool=_prune(second(v),lambda z:(z.heart,z.burns,z.shield,z.body+z.pts+z.spirit,z.sword),lambda z:z.hp*30+z.mana-z.ticks*.04)
    for x in pool:
        for sp in (5,6,7,8,9,10):
            z=x.copy().stat(b=99,s=sp,order='ET')
            if z.failed or z.spirit<sp:continue
            y=Strong(v,z);y.opened.add('OldManGate')
            y.go('WWEESSAAAWWWTTWW','E',U,'TT',M,'EE',ALTAR)
            if not y.failed:yield y
def gather(v):
    starters=_prune(heads(v),lambda z:(z.heart,z.spirit,z.body+z.pts,z.shield,z.sword),lambda z:z.hp*25+z.mana-z.ticks*.05)
    for x in starters:
        for sp in range(max(6,x.spirit),min(11,x.spirit+x.pts)+1):
            a=x.copy().stats(s=sp,b=99,order='ET').go((66,46),'E',MINE,'TTT',FLY,'E',P,'EEE',ELDER,'EEE',FLY,'EE')
            if a.failed:continue
            for extra in ('','ET','TE') if a.pts else ('',):
                z=a.copy()
                if extra:z.go(ALTAR).stats(b=99,s=99,order=extra)
                z.go(C,'E',J)
                if not z.failed:yield z
def crossing(v):
    for y in _prune(gather(v),lambda z:(z.heart,z.spirit,z.body,z.shield),lambda z:z.hp*40+z.bank()-z.ticks*.05):
        for k in ('EEE','TEE','heal'):
            z=y.copy()
            if k=='heal':z.heal(J)
            else:z.go(k)
            z.go((80,56),'E',(82,56),'T',(86,58),'TT')
            if z.failed:continue
            for bat in (1,0):
                a=z.copy()
                if bat:a.go(BAT,'T')
                a.go(WOLF,'T',EAST)
                if a.hp>.3 and not a.failed:yield a
def crossed(v):
    for x in _prune(crossing(v),lambda z:(z.heart,z.spirit,z.body+z.pts,z.shield,z.eaten>1),lambda z:z.hp*28+z.bank()-z.ticks*.09):
        for b in range(max(x.body,12),min(19,x.body+x.pts)+1):
            a=x.copy().stats(b=b,s=99,order='TE')
            for r in [0,1] if x.loot['tails']==8 else [0]:
                y=a.copy()
                if r:y.go((96,57),'T')
                y.go((97,56),'EE',(96,55),'EE').heal((94,55)).go(BEAST,'T')
                if not y.failed and y.hp>.35:yield y
def pick(v):
    prev=neo_east.reach
    try:
        neo_east.reach=crossed
        return neo_east.sewer(v,2)
    finally:neo_east.reach=prev
if __name__=='__main__':
    a=tt.load_checkpoint(int(sys.argv[2]),sys.argv[1])
    timer=time.perf_counter()
    v=fc.view(a)
    for fn in (left,second,heads,gather,crossing,crossed):
        xs=list(fn(v))
        best=sorted(xs,key=lambda x:-(x.mana+650*x.pots))
        print(fn.__name__,len(xs),len([q for q in xs if q.used[TW,'T']]),[(z.heart,z.body,z.spirit,z.pts,z.shield,z.burns,round(z.hp,2),round(z.mana+650*z.pots),int(z.ticks/60)) for z in best[:3]],round(time.perf_counter()-timer,2),flush=True)
    q=pick(v)
    print(q.keys,q.pos,q.failed,q.used[SEWER,'E'])
