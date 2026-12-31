"""Alternate town access, carrying money from the Old Man."""
import sub_east as u
from sub_east import *
from sub_east import _prune
C=(71,44);P=(52,48);J=(79,52);Q=(67,50)
def starter(v):
    for z,_ in u._altars(v):
        for m in range(6,11):
            if m<z.spirit:continue
            a=z.copy().stats(s=m,b=99,order='ET')
            a.go((66,46),'E',C,'E',MINE,'TTT',FLY)
            if not a.failed:yield a
def rich(v):
    for z in _prune(starter(v),lambda q:(q.heart,q.spirit,q.body),lambda q:q.bank()+q.hp*70-q.ticks*.09):
        for n in (1,2):
            a=z.copy().go('E'*n,P,'EEE',ELDER,'EEE','T',FLY,'E'*(3-n))
            if a.failed:continue
            a.go(ALTAR).stats(s=99,order='E').go(J)
            if a.failed:continue
            a.heal(J)
            a.go((80,56),'E',(82,56),'T',(86,58),'TT')
            if a.failed:continue
            for bat in (True,False):
                r=a.copy()
                if bat:r.go(BAT,'T')
                r.go(WOLF,'T',EAST)
                if not r.failed and r.hp>.35:yield r
def ready(v):
    for w in rich(v):
        for b in range(max(w.body,13),min(w.pts+w.body,18)+1):
            z=w.copy().stats(b=b,s=99,order='TE')
            z.go((97,56),'EE',(96,55),'EE').heal((94,55)).go(BEAST,'T')
            if not z.failed and z.hp>.4:yield z
def payment(z,limit):
    for early in (True,False):
        x=z.copy()
        if early:x.go(MANA,'E')
        if x.failed:continue
        for order in [[],[2],[2,3],[3],[1],[3,1],[2,3,1]]:
            w=x.copy()
            for i in order:w.go(VILLAGERS[i],'T')
            w.go(PAWN,'E',MANA)
            if w.failed or w.hp<.35:continue
            c._shops(w,[MANA]*(5-w.used[MANA,'E']))
            w.go(CITY_ALTAR).stats(h=99)
            if w.failed:continue
            q=c.advance(w,SEWER,'E',limit)
            if q.used[SEWER,'E']:yield q
def premium(v):
    n=max(1,ceil((2175-v.xp(SEWER,'E'))/20))
    opts=[]
    for z in _prune(ready(v),lambda q:(q.heart,int(q.hp/4)),lambda q:q.bank()+q.hp*40-q.ticks*.05):
        opts.extend(payment(z,n))
    return max(opts,key=lambda z:(z.used[SEWER,'E']+2)/(z.ticks+120),default=None)
def sewer(v):
    z=premium(v)
    if z:return z
    return u.sewer(v)
