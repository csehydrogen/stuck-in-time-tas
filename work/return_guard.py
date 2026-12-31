"""Adaptive guards route with delayed refills after trading cave bats."""
from rapid_forest import stream, Trial, BOTTLE, BEAST, GUARD, WEST, SOUTH, MANA, ELDER, ceil, level

def guard(s):
    """Return a complete, replayable Trial, or None if more training is needed.

    Reserve the last two pickups northwest of the Old Man for the return leg.
    Selling the bats first reduces mana overflow and saves potions for guards.
    Where supplies run out, stop before an unaffordable fight to train travel.
    """
    if not s['EatThem']:return None
    opts=[]
    partial=[]
    for b,m0 in ((4,3),(3,2),(4,2),(3,3)):
        a=stream(s,b,m0)
        if not a:continue
        n = a.used[SOUTH, "E"]
        a = Trial(s).run(a.keys[:-n] if n else a.keys)
        t=a.copy().go('E',(57,55),'T',SOUTH,'EE')
        if t.failed:t=a.go('EE',(57,55),'T',SOUTH,'E')
        a=t
        a.run('DDDDWWESSDDDDS EEWDDD'+'T'*10+'AA')
        if a.failed:continue
        for h in range(8,-1,-1):
            for m in (4,5,6,7):
                z=a.copy().stat(99,m,h,order='ERT').run('WWEESSAAAWWWTTWW')
                z.go('E',(70,50),'TT')
                if z.failed:continue
                if z.failed:continue
                for chest in (True,False):
                    u=z.copy()
                    if chest:u.go((71,44),'E')
                    u.go(MANA,'EE',(67,46)).stat(99,m,h,'ERT').go((66,46),'E')
                    u.go((65,45),'TTT',(60,46),'EEE',(52,48),'E',ELDER,'EEE',(52,48),'EE')
                    if u.failed:continue
                    y=u.go((53,56),'TT',(52,58),'E')
                    y.go((57,60),'E',(59,68),'EE',BOTTLE,'E',(59,68),'E',(57,60),'E')
                    y.go((54,53)).stat(99,m,h,'ERT')
                    y.go(WEST,'TEE')
                    if not y.failed and y.hp<24:y.go('T'*ceil((24-y.hp)/2))
                    y.go(BEAST,'T',(48,48),'EEE',GUARD)
                    if not y.used[BEAST,'T']:
                        if y.loot['booze'] and y.shield and y.used[WEST,'E']:
                            partial.append((y.used[WEST,'T']+int(y.pos==BEAST)*20,-y.ticks,y))
                        continue
                    while not y.failed and y.talks<35:
                        t=y.copy().run('R')
                        if t.failed:break
                        y=t
                    rank=3 if y.talks else 2 if y.used[(48,48),'E'] else 1
                    if y.failed:y=Trial(s).run(y.keys)
                    opts.append((rank,(y.talks+2)/(y.ticks+120)*(1 if y.hp>=.75 else .70),y))
    if opts:return max(opts,key=lambda item:item[:2])[2]
    if partial and level(s[BOTTLE,'E'])<5:
        return Trial(s).run(max(partial,key=lambda item:item[:2])[2].keys)
    return None
