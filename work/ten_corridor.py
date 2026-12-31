"""Optimise the first Assassin kill separately, while still building city experience."""
import ten_royal as y, sub_crates as q
from sub_crates import c,fc,Route,buy,sim,MINE,A,VILLAGERS,PAWN,MANA,SWORD,CITY_ALTAR,SHIELD,ALTAR,CH
from math import ceil
def collect(v,n,h,s,ncrab,fast):
    z=Route(v).go('WD'+'T'*10+'AASS')
    z.stats(h=h,b=99,s=s,order='RET').go('DSTSS')
    if z.failed:return
    if z.mana<310:z.go('E')
    z.go('D'*11+'T'*n+'AA')
    if z.failed:return
    z.stats(b=99)
    if z.mana<220:z.go('WWESS')
    z.go('AAAWWWTTWW')
    if ncrab==4:z.go('DDDTTAAA')
    if z.failed:return
    z.go('E'*min(3,max(0,ceil((z.mx-170-z.mana)/445)))).go('WWWW')
    z.stats(b=99)
    if fast:z.go((66,46),'E')
    z.go(MINE,'E')
    if not z.failed:return z
def initial(v):
    for n,crab in ((9,4),(10,2),(9,2),(10,4)):
        for h in (0,1,2,3):
            for s in (3,4,5,6):
                for barrel in (True,False):
                    x=collect(v,n,h,s,crab,barrel)
                    if not x:continue
                    z=x.copy().go(VILLAGERS[0],'T',CITY_ALTAR)
                    if z.failed:continue
                    z.stats(b=99)
                    for mode in ((1,2) if n==9 and crab==4 else (2,)):
                        w=z.copy()
                        if mode==2:w.go(VILLAGERS[1],'T')
                        w.go(PAWN,'E',MANA)
                        if w.failed:continue
                        a=w.go('E')
                        if a.failed:continue
                        for many in (False,True):
                            b=a.copy()
                            if many:
                                if mode==1 or b.gold<22:continue
                                b.go('E')
                            if b.failed or b.gold<11:continue
                            b.go(SWORD,'E',A,'T')
                            if not b.failed and b.hp>.2:yield b
def early(v):
    z=min(initial(v),key=lambda z:z.ticks,default=None)
    if z:return z,'Assassin'
    return q.train(v,3),'Boxes'
def evaluate(i=819,label='pu0',seed=124):
    import random
    a=sim.load_checkpoint(i,label);rand=random.Random(seed);roll=lambda:round(rand.uniform(14,26))
    t=0;first=0
    for n in range(115):
        v=fc.view(a)
        if n<20:z,k=q.train(v,3),'Boxes'
        else:
            z,k=early(v)
            if k=='Assassin':
                opts=list(y.options(v))
                if opts:
                    print(n,k,'main',round(t),round(z.ticks/60),round(z.bank()),round(z.arrival));break
                if not first:first=n
                if v.xp(A,'T')>300:
                    z,k=q.train(v,3),'Boxes'
        if n%10==0 or k=='Assassin':
            print(n,k,round(t),round(z.ticks/60),v.lv(A,'T'),v.lv((92,31),'C'),round(z.bank()),z.arrival,flush=True)
        t+=z.ticks/60
        sim.city_xp(a,v.rows,z,roll,True)
if __name__=='__main__':evaluate()
