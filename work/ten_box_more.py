"""Two-hat pretraining and alternate approach for the one-time royal journey."""
from ten_box import *
from math import ceil

def prepare(v,h,s,n=10,short=False,wh=11,wood=False):
    z=Route(v).go('WD'+'T'*10+'AASS')
    z.stats(b=99,h=h,s=s,order='RET').go('DSTSS')
    if z.failed or z.heart!=h:return
    if z.mana<270 or wood:z.go('E')
    if wood:z.go('DDDDWWESS'+'D'*7)
    else:z.go('D'*11)
    z.go('T'*n+'AA')
    if z.failed:return
    z.stats(b=99,s=s,order='ET')
    if z.mana<265:z.go('WWESS')
    z.go('AAAWWWTTWW')
    if not short:z.go('DDDTTAAA')
    if z.failed:return
    z.go('E'*min(3,max(0,ceil((z.mx-125-z.mana)/445)))).go('WWWW')
    z.stats(h=wh,b=99,order='RT')
    if not z.failed:return z

def train2(v,goal=20,rate=.4,wood=0,neg=3):
    best=None
    fast=v.lv(MANA,'R')>=10
    for s in ((2,3,4) if fast else (3,4)):
        for h in range(6,11):
            for n in ((10,9) if fast else (9,)):
                for w in range(wood+1):
                    z=prepare(v,h,s,n,wood=w)
                    if not z:continue
                    for job in (1,0):
                        a=market(z,True,job)
                        if not a or a.hp<=.5:continue
                        x=a.copy()
                        if v.lv(MANA,'R')<goal:x.go('R'*neg)
                        buy(x,[MANA,MANA,SWORD])
                        if v.lv(SWORD,'R')<10:x.go(SWORD,'R')
                        if x.sword<.8 or x.failed:continue
                        t=road(x)
                        if not t:continue
                        turns=sum(t.used[p,'C']+2*bool(t.used[p,'C']) for p in [(91,31),*( (92,k) for k in range(28,32))])
                        score=(15+rate*(turns-15))/(t.ticks+130)
                        if not best or score>best[0]:best=score,t
    return best[1] if best else q.train(v,3)

def pvp(v,limit=2):
    raw=[]
    for h in range(limit+1):
        for s in (3,4,5,6):
            for n in (10,9):
                for cut in (True,False):
                    x=prepare(v,h,s,n,cut,wh=0)
                    if not x:continue
                    for barrel in (True,False):
                        z=market(x,barrel,0)
                        if not z:continue
                        buy(z,[MANA,MANA,SWORD])
                        if z.failed or z.sword<.8:continue
                        z.go(A,'T')
                        if not z.failed and z.hp>.1 and z.bank()>1700:raw.append(z)
    return raw

def reach(v,threshold=2,**opts):
    if v.lv(CH,'T')>=2 or v.lv(A,'T')>=6:
        z=y.finish_prefix(v,True)
        if z:return z,'Stable'
    if v.lv((92,31),'C')>=11:
        raw=pvp(v,0 if not v.xp(CH,'T') else 4)
        if raw:
            z=y.throne.fast(v,raw)
            if z and z.used[CH,'T']>0:
                q1=z.copy().go(y.ALT)
                if not q1.failed:
                    for _ in range(q1.pts):
                        t=q1.copy().go('T')
                        if t.failed or t.mana<10:break
                        q1=t
                    if q1.mana>10:z=q1
                return z,'Chancellor'
        if v.lv(A,'T')>=6:return y.fast(v)
        candidate=min(attack(v),key=lambda z:z.ticks,default=None)
        if candidate and candidate.heart>=threshold:
            return candidate,'Assassin'
    return train2(v,**opts),'Boxes'

def test(end='first',seed=124,**opts):
    print(opts,flush=True)
    return run(lambda v:reach(v,**opts),seed=seed,end=end)
