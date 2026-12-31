"""In-memory early town routing. Applies only to synthetic state supplied by the campaign planner."""
from sub_market import *
import sub_market as m,rapid_sim as rs, eight_town_sam as sam, eight_town_hats as hats, ten_hat as hat, return_burn as rb
import ten_town_combo as tc
from math import ceil
def start(v):
    root=rb.Route(v).go('WD'+'T'*10+'AAESS')
    if root.failed:return
    for h in range(2,max(3,root.pts-1)):
        for sp in (2,3,4):
            if sp+h>root.pts:continue
            z=root.copy().stats(b=99,h=h,s=sp,order='RET').go('DSTSSTEE')
            if not z.failed:
                goal=16 if v.skills['ManaKill'] else 12
                for _ in range(max(0,ceil((goal-z.hp)/2))):
                    if z.mana<510:break
                    z.go('T')
            if z.failed:continue

            z.go('DDDDDS')
            if z.failed:continue
            for nr in [10,5,1]:
                x=z.copy().go('E'*nr)
                if x.failed:continue
                x.go('DDDEEWDDD'+'T'*10+'AA')
                if x.failed:continue
                yield x
def two(v):
    bases=better(start(v),lambda z:((z.heart,z.spirit,z.body,z.pts,z.burns),z.mana+z.hp*50-.15*z.ticks,z))
    for z in bases:
        for body in [4,6,99]:
            x=z.copy().stats(b=body,h=99,order='TR')
            if x.failed:continue
            a=x.copy().go('ASAAA')
            for count in (min(a.loot['rats'],10),a.loot['rats']):
                b=a.copy().go('E'*count)
                if b.failed:continue
                b.go((70,53),'EE',(70,55))
                if b.failed:continue
                b.stats(b=99)
                if not b.failed:yield b
            if z.burns>=10:yield x
def batch(v):
    pool=better(two(v),lambda z:((z.heart,z.spirit,z.body,z.burns),z.mana+z.hp*32-z.ticks*.32,z))
    for x in pool:
        y=x.copy().go('AAAWWWTTWW')
        if y.failed:continue
        y.go('EDDDTTAAAEEWWWW')
        if not y.failed:
            assert y.pos==ALTAR
            y.__class__=fc.Fast
            yield y
def summarize(v):
    xs=list(batch(v))
    return better(xs,lambda z:((z.heart,z.spirit,z.body),z.hp*42+z.bank()+z.burns*15-z.ticks*.35,z))
def parle(v,pt,target,key='R',gain=1.0):
    left=max(1,ceil((7.5*target*(target+19)-v.xp(pt,key))/20))
    opts=[]
    for q in mixed(v):
        if q.heart<3:continue
        for sp in (3,4,5,6,7):
            z=q.copy().stats(h=99,s=sp,order='ER')
            if z.spirit<sp:continue
            z.go((66,46),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE',FLY)
            if z.failed:continue
            for heal in (True,False):
                x=z.copy()
                if heal and v.skills['EatThem'] and x.hp<21 and x.eaten<2:
                    x.go('TE')
                    x.go('T'*max(0,ceil((24+2*v.skills['MaxHealth']-x.hp)/2)))
                else:x.go('EE')
                x.go(MINE,'E')
                if x.failed:continue
                if v.skills['MaxHealth'] or pt!=CAPORAL:opts.append(x.copy())
                if pt!=PRIEST:
                    x.go(PRIEST,'RT' if not v.skills['MaxHealth'] else 'T')
                    if not x.failed and x.hp>.2:opts.append(x)
    spots=better(opts,lambda z:((z.heart,z.spirit,z.pos,z.tails),z.bank()-z.ticks*.60+z.burns*15+z.tails*65,z))
    actions=[c.advance(s,pt,key,left) for s in spots]
    return max((r for r in actions if r.used[pt,key]),key=lambda r:(r.used[pt,key]+2)/(r.ticks+90-(r.burns+3*r.tails)*60*gain),default=None)
def rich_start(v):
    first=better(start(v),lambda z:((z.heart,z.spirit,z.body,z.pts),z.mana+z.burns*32+z.hp*22-z.ticks*.28,z))
    for x in first:
        for b in (4,6,8,99):
            q=x.copy().stats(b=b,h=99,order='TR').go('WWEESSAAAWWWTTWW')
            if q.failed:continue
            if q.mana<420:q.go('E')
            q.go('DDDTTAAA')
            if q.failed:continue
            need=min(2-q.used[(67,50),'E'],max(0,ceil((q.mx-q.mana-120)/440)))
            q.go('E'*need,'SSSSSSA')
            if q.failed:continue
            y=q.copy().go('EEEE')
            if y.failed:continue
            for n in (y.loot['rats'],0):
                z=y.copy().go('E'*n,'DWWWWWW')
                if z.failed:continue
                z.go('E'*(3-z.used[(67,50),'E']),'WWWW')
                if z.failed:continue
                assert z.pos==ALTAR
                z.__class__=fc.Fast
                yield z
def mixed(v):
    if hasattr(v,'nmix'):return v.nmix
    xs=list(rich_start(v))+list(batch(v))
    v.nmix=better(xs,lambda z:((z.heart,z.spirit,z.body,z.tails),z.hp*52+z.bank()+z.burns*18-z.ticks*.4,z))
    return v.nmix
def install(mode=1):
    old=m.speak
    def talk(v,pt,target,key='R'):
        if v.skills['VillagerAffinity']>=6 or v.skills['RodentAffinity']>=53:return old(v,pt,target,key)
        y=old(v,pt,target,key)
        a=parle(v,pt,target,key,gain=.40)
        if not a:return y
        if not y:return a
        score=lambda z,cost:(z.used[pt,key]+2)/max(1,z.ticks+90-cost)
        surcharge=(.42 if mode==3 else .36)*60*(a.burns+3*a.tails)
        if score(a,surcharge)>=score(y,0):return a
        return y
    m.speak=talk
    if mode>1:
        prev=m.burns
        def burnt(v):
            z=prev(v)
            if z:return z
            if v.skills['ManaKill']>=3:
                return hats.late(v,4) or hats.late(v,3) or hats.late(v,2)
        m.burns=burnt
