"""Offline search. Combine tail collection with double rat nests, early altar use and a split firefly heal."""
from eight_head import Trial,f,rf,sub,op,of,head,speed
from eight_head import Planner as Old
from math import ceil
import sys,time,random,collections
import tas_chain_test as tt
A=(70,55)
X=(70,50)
def strats(s,mode=0,quick=0):
    r=s['RodentAffinity']
    for b,m in [(0,1),(0,2),(1,1),(1,2),(2,2),(1,3),(2,3),(3,2)]:
        if quick and b>=2 and m==3:continue
        a=op.direct(s,b,m)
        if not a or a.failed:continue
        for w in ((0,1) if mode&1 and b>=1 else (0,)):
            z=a.copy()
            if w:z.go('DDDDWWESSDS')
            else:z.go('DDDDDS')
            if z.failed:continue
            for n in ([10,9,7,4,0] if mode&2 else [10,8]) if not quick else ([10,7] if not w else [5]):
                x=z.copy().run('E'*n+'DDD')
                if x.failed:continue
                if x.mana<x.mx-105:x.run('E')
                if x.mana<min(x.mx-95,630):x.run('E')
                x.run('WD')
                if x.failed:continue
                for add in (0,1,2):
                    if add>x.pts or b+add>3:continue
                    y=x.copy().stat(b+add,0,99,'TR').run('DD'+'T'*10+'AA')
                    if y.failed:continue
                    yield y
def merit(z):return z.mana*.04+z.hp*10-z.ticks
def cut(pool,key,rate=merit):
    best={}
    for z in pool:
        if z.failed:continue
        k=key(z)
        if k not in best or rate(best[k])<rate(z):best[k]=z
    return best.values()
def startpair(s,mode=0,quick=0):
    starts=cut(strats(s,mode,quick),lambda z:(z.body,z.sword,z.spirit,z.burns))
    for z in starts:
        for b1 in range(max(z.body,2),min(8,z.body+z.pts+1)):
            for m1 in range(max(z.spirit,2 if s['RodentAffinity']<36 else 1),min(4,z.spirit+z.pts-(b1-z.body)+1)):
                a=z.copy().stat(b1,m1,99,'TER')
                if a.failed:continue
                for stay in (False,True) if z.mana>525 and not quick else (False,):
                    t=a.copy()
                    if not stay:
                        t.run('WWE')
                        if t.mana<t.mx-145:t.run('E')
                        t.run('SS')
                    t.run('AAAWWWTTWW')
                    if not t.failed:yield t
def finish(s,mode=0,quick=0):
    arr=cut(startpair(s,mode,quick),lambda z:(z.body,z.spirit,z.burns,z.sword))
    for z in arr:
        for heal in ([0,1] if mode&4 and s['EatThem'] and z.hp<9 else [0]):
            for power in (1,0,2) if not heal else (0,):
                q=z.copy()
                if heal:
                    q.run('TEE')
                    q.run('T'*max(0,ceil((11-q.hp)/2)))
                else:
                    if power>0 and q.mana>=q.mx-145:continue
                    q.run('E'*power)
                q.run('DDDTTAAA')
                if q.failed:continue
                while not q.failed and q.mana<q.mx-80 and q.used[f.MANA,'E']+q.used[f.MANA,'T']<3:q.run('E')
                out=sub.consume(q.run('SSSSSSA'))
                if out and out.tails==4:yield out
def pick(s,mode,quick=0,wt=4):
    return max(finish(s,mode,quick),key=lambda z:(z.burns+wt*z.tails)/(z.ticks+20),default=None)
def show(z):
    if not z:return None
    return z.burns,z.tails,z.body,z.heart,z.spirit,z.hp,round(z.ticks/60,2)
if __name__=='__main__':
    t0=time.perf_counter()
    for i in (190,215,264,299,399,476):
        s=f.parse(tt.load_checkpoint(i,'nf0'))
        if len(sys.argv)>1:s['EatThem']=1
        old=Old().pick_late(s,54,23,7)[0]
        print('old',i,show(old),flush=True)
        for mode in (0,3,7):
            t=pick(s,mode)
            if t:t=head(s,speed(t,s))
            print(i,mode,show(t),round(time.perf_counter()-t0,2),flush=True)
