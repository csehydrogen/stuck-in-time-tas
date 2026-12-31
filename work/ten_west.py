"""Compare mana and HP use on the western path and shorten the last visit."""
import ten_wine as m, sub_west as w, sub_booze as b
from ten_wine import *
from math import ceil
def pre(s):
    for a in m.vals(m.center(s)):
        if a.used[m.E,'E']!=2:continue
        for h in range(max(3,a.heart),9):
            for mp in range(4,9):
                y=a.copy().stat(99,mp,h,'ERT')
                y.go('WWEESSAAAWWWTTWW', 'E',(70,50),'TT')
                if y.failed:continue
                for chest in (False,True):
                    x=y.copy()
                    if chest:x.go(m.C,'E')
                    x.go(MANA,'EE',m.U).stat(99,mp,h,'ERT').go(m.B,'E',m.M,'TTT',m.L,'EEE',m.P,'E',ELDER,'EEE',m.P,'EE')
                    if not x.failed:yield x
def reach(s):
    for y in m.vals(pre(s)):
        if y.sword==.2 and y.body<9 or y.sword==.5 and y.body<7:continue
        x=y.go(m.D,'TT')
        if x.failed:continue
        for shield in (True,False):
            if x.sword==.2 and not shield and x.body<12:continue
            q=x.copy()
            if shield:q.go(m.H,'E')
            z=max(m.pickup(q),key=lambda z:z.mana+z.pots*650-z.ticks*.055,default=None)
            if not z:continue
            z.go(m.Q).stat(99).go(WEST,'TEE')
            if z.failed:continue
            z.go('T'*max(0,ceil((24-z.hp)/2)),BEAST,'T',(48,48))
            if not z.failed and z.hp>.2:yield z
def bests(y):
    for healing in (0,1):
        if healing and y.hp>8:continue
        t=y.copy()
        if healing:t.go('TEE','T'*max(0,ceil((10-t.hp)/2)))
        else:t.go('EEE')
        t.go(GUARD)
        if t.failed:continue
        z=b.say(t)
        if not healing and z.talks:yield z
        if z.hp<2.5:continue
        for k in range(0,min(z.talks,10)+1):
            v=West(z.s).run(z.keys[:len(z.keys)-k]+'SAAAAATDDDDDW')
            if not v.failed and v.hp>.25:
                yield b.say(v)
                break
def pick(s,target=0):
    before=level(s[GUARD,'R'])
    need=1 if before>=20 else ceil((5850-s[GUARD,'R'])*(1+before//10/3)/20)+2
    def value(x):
        prefix=2 if x.used[FIREBAT,'T'] and before<17 else 0
        n=min(x.talks,need)
        return (n+2+prefix)/(x.ticks+100)
    options=[]
    for q in m.vals(reach(s)):
        for z in bests(q):
            if not z.talks:continue
            if before>=20:
                z=West(s).run(z.keys[:z.keys.index('R',z.keys.index(m.f.walk((48,48),GUARD,True))+len(m.f.walk((48,48),GUARD,True)))+1])
                assert z.talks>=1
            options.append(z)
    return max(options,key=value,default=None)

def demo(label,start,seed=124):
    import tas_chain_test as tt
    rand=random.Random(seed)
    a=tt.load_checkpoint(start,label);s=parse(a);sec=0;now=perf_counter()
    for i in range(50):
        before=level(s[GUARD,'R'])
        z=pick(s)
        if not z:
            print('fallback',i)
            z=guard(s) or pursue(s)
        if not z:break
        s,z=replay(s,z.keys,lambda:round(rand.uniform(14,26)))
        s['SpiritControl','xp']+=tt.ff_xp(z)
        s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
        sec+=z.ticks/60
        print(i,before,z.talks,round(sec),z.heart,z.spirit,z.body,z.sword,z.shield,z.used[FIREBAT,'T'],round(perf_counter()-now,1),flush=True)
        if before>=20:break
if __name__=='__main__':demo(sys.argv[1],int(sys.argv[2]))
