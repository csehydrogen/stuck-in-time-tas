"""Guard route with sword, one-way booze, and a shifted west recharge."""
import sub_west as w,tas_forest as f
from sub_west import West,stream,GUARD,BEAST,BOTTLE,ELDER,MANA,WEST,SOUTH,ceil,FIREBAT
from collections import Counter
import time
def frame(s):
    for b,m0 in [(4,3),(4,2),(3,3),(3,2),(5,2)]:
        a=stream(s,b,m0)
        if not a:continue
        a=West(s).run(a.keys.rstrip('E'))
        t=a.copy().go('E',(57,55),'T',SOUTH,'EE')
        if t.failed:t=a.go('EE',(57,55),'T',SOUTH,'E')
        if t.failed:continue
        t.run('DDDDWWESSDDDDS EEWDDD'+'T'*10+'AA')
        if t.failed:continue
        for h in range(8,2,-1):
            for m in (4,5,6,7,8):
                z=t.copy().stat(99,m,h,'ERT').run('WWEESSAAAWWWTTWW')
                if z.failed:continue
                z.go('E',(70,50),'TT')
                if z.failed:continue
                for chest in (True,False):
                    u=z.copy()
                    if chest:u.go((71,44),'E')
                    u.go(MANA,'EE',(67,46)).stat(99,m,h,'ERT').go((66,46),'E')
                    u.go((65,45),'TTT',(60,46),'EEE',(52,48),'E',ELDER,'EEE',(52,48),'EE')
                    if not u.failed:yield u
def rank0(z):
    return z.mana+z.pots*650+min(z.hp,11)*30-z.ticks*.28
def prep(s):
    best={}
    for z in frame(s):
        sig=z.body,z.heart,z.spirit,z.sword
        if sig not in best or rank0(z)>rank0(best[sig]):best[sig]=z
    for z in best.values():
        if z.sword==.2 and z.body<10 or z.sword==.5 and z.body<8:continue
        y=z.go((53,56),'TT')
        if y.failed:continue
        for shield in (True,False):
            q=y.copy()
            if shield:q.go((52,58),'E')
            q.go((57,60))
            if q.failed:continue
            for start,end in ((1,2),(1,1),(0,1),(0,2)):
                r=q.copy().go('E'*start,(59,68),'E'*end,BOTTLE,'E',(59,68),'E'*(3-end),(57,60),'E'*(2-start))
                if r.failed:continue
                r.go((54,53)).stat(b=99,order='T')
                if r.failed:continue
                r.go(WEST,'TEE')
                if r.failed:continue
                if r.hp<24:r.go('T'*ceil((24-r.hp)/2))
                r.go(BEAST,'T',(48,48),'EEE',GUARD)
                if not r.failed and r.hp>.28:yield r
def say(z):
    for i in range(80):
        t=z.copy().run('R')
        if t.failed:break
        z=t
    return z
def candidates(s):
    best={}
    for z in prep(s):
        sig=z.heart,z.spirit,z.body
        if sig not in best or rank0(z)>rank0(best[sig]):best[sig]=z
    for u in best.values():
        y=say(u)
        yield y
        if y.hp<=2:continue
        for k in range(min(y.talks,8)+1):
            z=West(s).run(y.keys[:len(y.keys)-k]+'SAAAAATDDDDDW')
            if not z.failed and z.hp>.2:
                yield say(z)
                break
def pick(s):
    return max(candidates(s),key=w.rank,default=None)
def demo(label='o0',i=610,seed=124):
    import random, tas_chain_test as tt
    rng=random.Random(seed)
    s=w.parse(tt.load_checkpoint(i,label))
    sec=0;t=time.perf_counter()
    for i in range(40):
        z=pick(s)
        if not z:print('No route');break
        before=f.level(s[GUARD,'R'])
        s,z=w.replay(s,z.keys,lambda:round(rng.uniform(14,26)))
        sec+=z.ticks/60
        print(i,before,z.talks,round(sec),z.heart,z.spirit,z.body,z.sword,z.shield,z.used[FIREBAT,'T'],int(time.perf_counter()-t),flush=True)
        if before>=20:break
if __name__=='__main__':demo()
