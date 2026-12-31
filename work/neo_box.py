"""Round-trip training of the five crossing tiles, simulator only."""
from eight_late import *
from math import ceil
BOX=((91,31),(92,31),(92,30),(92,29),(92,28))
def points(z):return sum(z.used[p,'C']+2*bool(z.used[p,'C']) for p in BOX)
def initial(n=656,label='ek0'):return sim.load_checkpoint(n,label)

def walk(z,limit=400):
    z.go((92,31),'WWWW')
    if z.failed:return None
    # Start above the five crossing tiles, then alternate south and north.
    while not z.failed and points(z)<limit:
        for key in 'SSSSAADDWWWW':
            y=z.copy().go(key)
            if y.failed or y.mana<15:return z
            z=y
            if points(z)>=limit:return z
    return z
def big(v,loadout=0,focus=10,wood=0):
    for h in range(10,3,-1):
        for s in (3,4,5,2):
            if h+s>13:continue
            z=m.prepare(v,h,s,10,False,wh=h,wood=wood)
            if not z:continue
            z.go((66,46),'E',MINE,'E',VILLAGERS[0],'T',CITY_ALTAR).stats(b=99)
            z.go(VILLAGERS[1],'T')
            if z.failed:continue
            if loadout==1:
                z.go(PAWN,'E')
                buy(z,[MANA,SWORD])
            elif loadout==2:
                z.go(PAWN,'E')
                buy(z,[MANA])
            z.go(VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E',CITY_ALTAR)
            if z.failed or z.hp<.25:continue
            for sp in range(s,min(s+z.pts,focus)+1):
                y=z.copy().stats(s=sp,h=99,order='ER')
                if y.failed:continue
                y.go(MANA)
                if y.failed:continue
                if y.gold<12:continue
                y.go('E')
                if y.failed:continue
                yield y

def load(y,merchant=3,sword=True):
    z=y.copy()
    if z.v.lv(MANA,'R')<20 and merchant:
        z.go('R'*merchant)
    if z.failed:return
    hold=(12-min(5,z.v.lv(SWORD,'R')//10)) if sword and not z.used[SWORD,'E'] else 0
    price=12-min(5,z.lv(MANA,'R')//10)
    z.go('E'*min(5-z.used[MANA,'E'],(z.gold-hold)//price))
    if hold:buy(z,[SWORD])
    if z.v.lv(SWORD,'R')<10:z.go(SWORD,'R')
    if z.failed:return
    return z

def four(v,rate=1,merchant=3,style=(0,),wood=(0,),lim=400,limit_s=9,need=1):
    best=None
    seen={}
    for i in style:
        for w in wood:
            for y in big(v,i,limit_s,w):
                z=load(y,merchant,sword=need)
                if not z:continue
                sig=(z.spirit,z.heart,z.big,z.used[SWORD,'E'])
                if sig not in seen or seen[sig].ticks-.16*seen[sig].bank()>z.ticks-.16*z.bank():
                    seen[sig]=z
    for z in seen.values():
        y=walk(z,lim)
        if not y:continue
        score=(15+rate*(points(y)-15))/(y.ticks+100)
        if not best or score>best[0]:best=score,y
    return best[1] if best else m.train2(v)
def policy(v,fn=four,threshold=2,**kwargs):
    if v.lv((92,31),'C')>=11:
        if v.xp(A,'T'):
            z=early(v)
            if z:return z,'Stable'
        if v.xp(CH,'T') or v.lv(A,'T')>=2:return surge.simple(v)
        cand=min(m.attack(v),key=lambda z:z.ticks,default=None)
        if cand and cand.heart>=threshold:return cand,'Assassin'
    return fn(v,**kwargs),'Boxes'
def trial(fn=four,seed=124,trace=0,n=656,**kwargs):
    print('run',getattr(fn,'__name__',str(fn)),kwargs,flush=True)
    return test(a=initial(n),seed=seed,policy=lambda v:policy(v,fn,**kwargs),trace=trace)
def trim(v,rate=.3,goal=20,merchant=3,wood=0,cap=20,focus=12):
    fast=v.lv(MANA,'R')>=10
    best=None
    for h in range(10,4,-1):
        for s in ((2,3,4) if fast else (3,4,5)):
            if s+h>13:continue
            for w in range(wood+1):
                n=10 if fast else 9
                z=m.prepare(v,h,s,n,wh=focus,wood=w)
                if not z:continue
                for mode in (0,1):
                    y=m.market(z,True,mode)
                    if not y or y.hp<.25:continue
                    y.go('E')
                    if v.lv(MANA,'R')<goal:y.go('R'*merchant)
                    buy(y,[MANA,SWORD])
                    if y.sword<.8 or y.failed:continue
                    if v.lv(SWORD,'R')<10:y.go('R')
                    z1=walk(y,limit=cap)
                    if not z1:continue
                    score=(15+rate*(points(z1)-15))/(z1.ticks+100)
                    if not best or score>best[0]:best=score,z1
    return best[1] if best else m.train2(v)
def active(v,rate=.5,cap=28,merchant=3,wood=1,focus=12):
    best=None
    mode=v.lv(MANA,'R')>=10
    for h in range(10,4,-1):
        for s in ((2,3,4) if mode else (3,4,5,2)):
            if h+s>13:continue
            for w in range(wood+1):
                for n in ((10,) if mode else (9,10)):
                    z=m.prepare(v,h,s,n,wh=focus,wood=w)
                    if not z:continue
                    for job in (0,1):
                        y=m.market(z,True,job)
                        if not y or y.hp<.3:continue
                        y.go('E')
                        if y.failed:continue
                        q=merchant if v.lv(MANA,'R')<20 else 0
                        if q:y.go('R'*q)
                        if y.failed:continue
                        price=lambda p:12-min(5,y.lv(p,'R')//10)
                        sword=y.gold>=price(MANA)+price(SWORD)
                        if sword:buy(y,[MANA,SWORD])
                        else:buy(y,[MANA,MANA])
                        if y.failed:continue
                        if v.lv(SWORD,'R')<10:y.go(SWORD,'R')
                        if y.failed:continue
                        t=walk(y,limit=cap)
                        if not t:continue
                        score=(15+rate*(points(t)-15)+3*int(sword))/(t.ticks+100)
                        if not best or score>best[0]:best=score,t
    return best[1] if best else m.train2(v)

def simple(v):
    """Adaptive two-villager plan with optional eight-forge fallback."""
    if v.lv((92,31),'C')>=11:
        import eight_late_final
        z=early(v)
        if not z and v.lv(A,'T')>=1 and v.lv(CH,'T')<=2:z=eight_late_final.extra(v)
        if z:return z,'Stable'
        if v.xp(CH,'T') or v.lv(A,'T')>=2:return surge.simple(v)
        cand=min(m.attack(v),key=lambda z:z.ticks,default=None)
        if cand and cand.heart>=2:return cand,'Assassin'
    return active(v,rate=.4,focus=13),'Boxes'

if __name__=='__main__':
    import ten_run
    ten_run.setup(royal=4)
    test(a=initial(),policy=simple,trace=30)
