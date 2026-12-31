from eight_town import *
import eight_town as ob
def greens(v):
    for y in down(v):
        y.go(WEST,'T',(48,48))
        if y.failed:continue
        for use in (0,1):
            x=y.copy().go('EEE' if not use else 'TEE')
            x.go((42,54),'TT',(44,54),'E',(43,54),'E',WALT2)
            if not x.failed:yield x
def earn(v):
    for y in better(greens(v),lambda z:((z.body,z.spirit,z.heart,z.eaten),z.hp*85+z.bank()-.19*z.ticks,z)):
        for sp in (5,7,9):
            t=y.copy().stats(s=sp,b=99,order='ET')
            if t.failed:continue
            yield t.copy()
            t.go((31,56),'E',(30,54),'T'*10)
            if t.failed:continue
            for mode in [0,1,2,3]:
                z=t.copy()
                if mode>1:z.go((26,50),'T',(24,47),'TT')
                if mode==3:z.go((32,47),'T',WOLF2,'T',BAT2,'T',WALT2)
                else:
                    z.go((31,57),'EEE')
                    if mode:z.go(BAT3,'T')
                    z.go((34,57),'EEE',WALT2)
                if not z.failed:yield z
def western(v):
    pool=better(earn(v),lambda z:((z.heart,z.spirit,z.body+z.pts,z.eaten),z.hp*70+z.bank()-z.ticks*.16,z))
    for y in pool:
        t=y.stats(b=99)
        if t.failed:continue
        t.go(WESTFLY,'EEE',FISH,'T')
        if t.failed:continue
        if t.eaten:t.go((57,60),'EE')
        else:t.go((57,60),'TE')
        t.go(ELDER,'T',FLY,'EE',MINE,'E')
        if not t.failed:yield t
def install(i=0):
    base=ob.townstart
    def merge(v):
        yield from western(v)
        if i&1:yield from base(v)
    ob.townstart=merge
    ob.install(1)
