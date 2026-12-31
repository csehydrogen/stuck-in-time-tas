"""Sacrifice remaining loot in the village loops, possibly including rats."""
from sub_market import *
from return_burn import Route as Farmer
mode=1
def burn(v):
    lists=town(v)
    if mode>=2:
        data=[]
        for h in [4,5,6,7,8]:
            for m in (3,4):
                z=Farmer(v).go('WD'+'T'*10+'AASS')
                z.stats(b=99,s=m,h=h,order='RET')
                z.go('DSTSS')
                if z.failed:continue
                if z.mana<330:z.go('E')
                if mode==3:
                    z.go('DDDDWWESSDS','E','WDDD')
                    if not z.failed:z.go('SEWDDD'+'T'*10+'AA')
                else:
                    z.go('DDDDWWESSDDDDS')
                    if z.failed:continue
                    if z.mana<230:z.go('E')
                    z.go('WDDD'+'T'*9+'AA')
                if z.failed:continue
                z.stats(b=99)
                if z.mana<380:z.go('WWEESS')
                z.go('AAAWWWTTWWEDDDTTAAAEEWWWW')
                if not z.failed:data.append(fc._fast(z))
        nv=fc.view(v.a.copy())
        nv.north=data
        nv.fastp=[]
        lists=lists+town(nv)
    poss=[]
    for z in lists:
        n=z.loot['hats']
        if n<2:continue
        q=z.copy().go(CITY_ALTAR).stats(h=99)
        for priest in (True,False):
            y=q.copy()
            if priest:y.go(PRIEST,'T')
            if y.failed or y.hp<.75:continue
            y.go(SEWER,'E')
            if y.pos!=MINE:continue
            y.go(BONFIRE,'E'*n)
            if y.failed:continue
            y.__class__=Farmer
            while y.loot['rats'] or y.loot['tails']:
                a=y.copy().go('E')
                if a.failed:break
                y=a
            va=y.burned['VillagerAffinity']/460
            benefit=va+(.11 if priest else 0)+.025*y.burned['CritterAffinity']/75+.010*y.burned['RodentAffinity']/55
            poss.append((benefit/(y.ticks+115),y))
    return max(poss,key=lambda p:p[0])[1] if poss else None
