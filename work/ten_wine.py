"""Alternate progression to the west using only simulated movements."""
from sub_west import *
from sub_booze import say
from collections import Counter
from time import perf_counter
import random,sys
F=(57,60);G=(59,68);E=(69,56);K=(57,55);P=(52,48);C=(71,44);X=(70,50);B=(66,46);U=(67,46);L=(60,46);M=(65,45);Q=(54,53);D=(53,56);H=(52,58)
def pickup(x):
    for m,n in ((1,1),(1,2),(2,2),(2,1),(0,2)):
        y=x.copy().go(F,'E'*m,G,'E'*n,BOTTLE,'E',G,'E'*(3-n),F,'E'*(2-m))
        if not y.failed:yield y
def starts(s):
    for b in (3,4,5):
        for m in (3,4,5,6):
            a=stream(s,b,m)
            if not a:continue
            z=West(s).run(a.keys.rstrip('E'))
            for k in (1,2,3):
                u=z.copy().go('E'*k,K,'T',SOUTH,'E'*(3-k))
                if u.failed:continue
                best=max(pickup(u),key=lambda r:r.mana,default=None)
                if best:
                    for wood in (True,False):
                        v=best.copy()
                        if wood:v.go((65,53),'E')
                        if v.failed:continue
                        v.go(E,'EEWDDD'+'T'*10+'AA')
                        if not v.failed:yield v
def center(s):
    for b,m in [(3,2),(4,2),(4,3),(3,3),(3,4),(5,3)]:
        a=stream(s,b,m)
        if not a:continue
        z=West(s).run(a.keys.rstrip('E'))
        for k in (1,2):
            u=z.copy().go('E'*k,K,'T',SOUTH,'E'*(3-k))
            if u.failed:continue
            u.run('DDDDWWESSDDDDS')
            if u.failed:continue
            for hold in [0,1]:
                v=u.copy().run('E'*(2-hold)+'WDDD'+'T'*10+'AA')
                if v.failed:continue
                yield v
            break
def vals(xs,score=None):
    tab={}
    if not score:score=lambda z:z.mana+z.pots*650+min(z.hp,5)*50-z.ticks*.21
    for z in xs:
        if z.failed:continue
        sig=(z.heart,z.spirit,z.body,z.sword,z.pts,z.used[E,'E'])
        if sig not in tab or score(z)>tab[sig][0]:tab[sig]=score(z),z
    return [z for _,z in tab.values()]
def winery(s):
    for a in vals(center(s)):
        for h in range(max(3,a.heart),8):
            for m in range(5,9):
                y=a.copy().stat(99,m,h,'ERT')
                if y.failed or y.body<4 or y.heart<h:continue
                y.go('WWEESS')
                if y.failed:continue
                r=max(pickup(y),key=lambda t:t.mana,default=None)
                if not r:continue
                if r.used[E,'E']<2:r.go(E,'E')
                r.go((67,52),'TTWW')
                if not r.failed:yield r
def full(x):
    for sw in (True,False):
        q=x.copy().go('E',X,'TT')
        if sw:q.go(C,'E')
        q.go(MANA,'EE',U).stat(99,0,0,'T').go(B,'E')
        if q.failed:continue
        q.go(M,'TTT',L,'EE',P,'E',ELDER,'EEE',P,'EE')
        if q.failed:continue
        for extra in (True,False):
            y=q.copy()
            if extra:y.go(D,'TT',H,'E',Q).stat(99)
            y.go(WEST,'TEE')
            if y.failed:continue
            y.go('T'*max(0,ceil((24-y.hp)/2)),BEAST,'T',(48,48),'EEE',GUARD)
            if not y.failed and y.hp>.25:yield y
def routes(s,early=0):
    first=[]
    if early:
        for a in vals(starts(s)):
            for h in (3,4,5,6):
                for m in (4,5,6,7):
                    x=a.copy().stat(99,m,h,'ERT').run('WWEESSAAAWWWTTWW')
                    if not x.failed:first.append(x)
    else:first=list(winery(s))
    for x in vals(first):
        for y in full(x):yield say(y)
def pick(s):
    return max(routes(s),key=rank,default=None)
def demo(label,start,mode=0):
    import tas_chain_test as tt
    rng=random.Random(124)
    a=tt.load_checkpoint(start,label);s=parse(a);sec=0;now=perf_counter()
    for i in range(37):
        before=level(s[GUARD,'R'])
        z=pick(s)
        if not z:
            print('missing',i)
            if mode==0:break
            z=guard(s) or pursue(s)
        if not z:break
        s,z=replay(s,z.keys,lambda:round(rng.uniform(14,26)))
        s['SpiritControl','xp']+=tt.ff_xp(z)
        s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
        sec+=z.ticks/60
        print(i,before,z.talks,round(sec),z.heart,z.spirit,z.body,z.sword,z.shield,round(perf_counter()-now,1),flush=True)
        if before>=20:break
if __name__=='__main__':demo(sys.argv[1],int(sys.argv[2]),1)
