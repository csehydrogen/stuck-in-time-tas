"""Game simulator route, eastern shop using three rat nests."""
import eight_town as w
from eight_east import *
import eight_east as u
from ten_cross import _prune
H=(52,58);D=(53,56);G=(54,53);G2=(40,53);REV=(48,48);F2=(34,57);F3=(31,57);BAT2=w.BAT2
def prepare(v):
    for y in u.choose(u.start(v)):
        if y.used[M,'E']<3:continue
        y.__class__=w.Full
        for sp in [5,6,7,8,9]:
            if y.spirit>sp:continue
            x=y.copy().stats(b=99,s=sp,order='ET').go((66,46),'E')
            if x.failed or x.body<6:continue
            for chord in (1,0):
                z=x.copy()
                if chord:z.go(C,'E')
                z.go(MINE,'TTT',FLY,'EEE',P,'E',ELDER,'EEE',P,'EE',D,'TT',H,'E',G).stats(b=99)
                if z.failed:continue
                if z.hp>7 and z.bank()>1150:
                    q=z.copy().go(w.WEST,'T',REV)
                    if not q.failed:yield q
                if z.hp<22:
                    z.heal(w.WESTFLY)
                    z.go(w.WEST,'T',REV)
                    if not z.failed:yield z
def pass1(v):
    for x in _prune(prepare(v),lambda z:(z.heart,z.spirit,z.body,z.sword),lambda z:z.bank()+z.hp*45-z.ticks*.11):
        if x.hp>7:
            z=x.copy().go('EEE',BAT2,'T')
            if not z.failed:yield z
        if x.eaten<2:
            y=x.copy().heal(REV).go(BAT2,'T')
            if not y.failed:yield y
def gate(v):
    for a in pass1(v):
        z=a.copy().go((42,54),'TT',(44,54),'E',(43,54),'E',G2)
        if z.failed:continue
        for sp in range(z.spirit,z.spirit+z.pts+1):
            q=z.copy().stats(b=99,s=sp,order='ET')
            if not q.failed:yield q
def lift(v):
    for a in gate(v):
        if a.hp<3:continue
        q=a.copy().go((31,56),'E',(30,54),'T'*10,F3,'EEE',F2,'EEE',G2)
        if q.failed:continue
        for sp in (q.spirit,9,11):
            z=q.copy().stats(s=sp,b=99,order='ET')
            if not z.failed:yield z
def east(v):
    sets=_prune(lift(v),lambda z:(z.heart,z.spirit,z.body),lambda z:z.hp*53+z.bank()-.11*z.ticks)
    for a in sets:
        q=a.copy().go(G,w.WESTFLY,'E'*(3-a.used[w.WESTFLY,'E']-int(a.used[w.WESTFLY,'T']>0)),(60,50),'EE')
        if q.sword<.5:q.go(C,'E')
        q.go(J,'EEE',(80,56),'E',(82,56),'T',(86,58),'TT')
        if q.failed:continue
        for bat in (True,False):
            z=q.copy()
            if bat:z.go(BAT,'T')
            z.go(WOLF,'T',EAST)
            if not z.failed:yield z
if __name__=='__main__':
    a=tt.load_checkpoint(int(sys.argv[2]),sys.argv[1]);v=fc.view(a)
    for fn in [prepare,pass1,gate,lift,east]:
        xs=list(fn(v));print(fn.__name__,len(xs),[(x.body,x.spirit,x.heart,int(x.hp),x.pots,int(x.mana),round(x.ticks/60),x.eaten) for x in sorted(xs,key=lambda x:-x.bank())[:4]],flush=True)
