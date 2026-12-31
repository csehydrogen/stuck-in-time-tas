from eight_town import *
import ten_hat as hat
def intro(v):
    for q in list(gather(v))+north(v):
        if q.heart<2:continue
        for s in (3,4,5):
            x=q.copy().stats(s=s,b=99,order='ET')
            if x.body<6:continue
            for sword in (False,True):
                z=x.copy()
                if sword:z.go((71,44),'E')
                z.go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
                if not z.failed:yield z
def moves(v):
    grain=better(intro(v),lambda z:((z.heart,z.spirit,z.body,z.sword,'OldManGate' in z.opened),z.hp*60+z.bank()-z.ticks*.7,z))
    for y in grain:
        z=y.copy().go('T')
        if not z.failed:
            z.go(FLY,'TE')
            z.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-z.hp)/2)))
            z.go(MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
            if not z.failed:yield z
        if 'OldManGate' not in y.opened:continue
        z=y.go((53,56),'TT',(52,58),'E',WALT).stats(b=99)
        if z.failed:continue
        for fish in (True,False):
            r=z.copy().go(WESTFLY,'EEE')
            if fish:r.go(FISH,'T',(57,60),'EE')
            r.go(ELDER,'T')
            if r.failed:continue
            r.go(FLY,'TE')
            r.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-r.hp)/2)))
            r.go(MINE,'E',VILLAGERS[0],'T',CITY_ALTAR)
            if not r.failed:yield r
def late(v,lo=4):
    cands=[]
    starts=better(moves(v),lambda z:((z.body,z.sword,z.heart,z.spirit,z.shield,z.gold),z.hp*45+z.bank()-z.ticks*.68,z))
    for q in starts:
        for h in (0,99):
            for sp in (q.spirit,5,7):
                if sp!=q.spirit and q.spirit>=sp:continue
                z=q.copy().stats(s=sp,h=h,b=99,order='ERT')
                z.go(VILLAGERS[1],'T',MANA,'E'*(z.gold//12))
                for p in VILLAGERS[2:lo]:z.go(p,'T')
                z.go(CITY_ALTAR)
                if z.failed or z.hp<.7:continue
                r=z.copy().stats(h=99)
                r.go(PRIEST,'T',SEWER,'E',BONFIRE,'E'*lo)
                if not r.failed:cands.append(r)
    return min(cands,key=lambda z:z.ticks,default=None)
def install(mode=0):
    old=m.burns
    def burn(v):
        y=old(v)
        if not y or (mode&1 and y.ticks>4800):q=late(v)
        else:q=None
        z=min([x for x in (y,q) if x],key=lambda z:z.ticks,default=None)
        if z is None and (mode&2):
            z=late(v,3) or late(v,2)
        if z:
            while z.loot['tails']:
                a=z.copy().go('E')
                if a.failed:break
                z=a
        return z
    m.burns=burn
    import eight_town
    eight_town.install(1)
