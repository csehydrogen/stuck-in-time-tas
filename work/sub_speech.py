"""Combine priest rewards with the Caporal, the smith and the sewer."""
from sub_market import *
legacy=speak
def mixed(v,pt,target,key='R'):
    left=max(1,ceil((7.5*target*(target+19)-v.xp(pt,key))/20))
    baseline=legacy(v,pt,target,key)
    if pt==PRIEST or v.skills['ManaKill']>=3 and pt!=SEWER:return baseline
    opts=[]
    for q in north(v)+fc.prefixes(v):
        if q.heart<3 or q.hp<.6:continue
        for s in (4,5,6,8):
            r=q.copy().stats(s=s,h=99,order='ER')
            r.go((66,46),'E',MINE,'TTT',FLY)
            if r.failed:continue
            r.go((52,48),'EEE',ELDER,'EEE',FLY)
            if r.failed:continue
            for heal in (False,True):
                y=r.copy()
                if heal and y.s['EatThem'] and y.eaten<2*y.s['EatThem'] and y.hp<22+2*y.s['MaxHealth']:
                    y.go('TEE')
                    y.go('T'*max(0,ceil((24+2*y.s['MaxHealth']-y.hp)/2)))
                else:y.go('EEE')
                y.go(MINE,'E',PRIEST,'T')
                if not y.failed and y.hp>.75:opts.append(y)
    a=better(opts,lambda z:((z.heart,z.spirit),z.bank()-z.ticks*.55,z))
    y=c.best([c.advance(z,pt,key,left) for z in a],pt,key)
    if not y or not y.used[pt,key]:return baseline
    if not baseline or (y.used[pt,key]+2)*(baseline.ticks+90)>.91*(baseline.used[pt,key]+2)*(y.ticks+90):return y
    return baseline
