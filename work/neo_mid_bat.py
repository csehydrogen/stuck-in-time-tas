from neo_mid_trade import *
import neo_mid_trade as trade
EFLY=(79,52)
BAR=(80,56)
def chase(z):
    z=z.copy()
    z.__class__=fc.Fast
    for p in [(69,56),(70,53)]:
        n=int(c.tr.elements[p][-1])-z.used[p,'E']
        if n>0:z.go(p,'E'*n)
    if z.pts:z.go((70,55)).stats(b=99)
    if z.failed:return
    z.go(EFLY)
    if z.failed:return
    if z.eaten<2 and z.hp<15:z.heal(EFLY)
    else:z.go('EEE')
    z.go(BAR,'E',BAT,'T')
    if not z.failed and z.hp>.1:return z
def fastest(v,all=False):
    out=[]
    for z in sam.candidates(v):
        q=chase(z)
        if q:out.append(q)
    return min(out,key=lambda z:z.ticks,default=None)
def install(mode=7):
    trade.install(3)
    prev=m.burns
    def more(v):
        if v.skills['SpiritControl']<(2 if mode==7 else 3):
            z=fastest(v)
            if z:return z
        return prev(v)
    m.burns=more
