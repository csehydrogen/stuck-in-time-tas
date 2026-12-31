"""Optimize the spent-mana deadline and spare health together."""
import ten_court as court,ten_box_more as mod,ten_box_surge as sg
from ten_box_more import *
from math import ceil
stock=mod.pvp
def firsts(v,limit=0):
    for n in (10,9):
        for h in range(limit+1):
            base=Route(v).go('WD'+'T'*10+'AASS')
            for sp in range(2,6):
                z=base.copy().stats(b=99,h=h,s=sp,order='RET').go('DSTSS')
                if z.failed:continue
                for snack in (0,1):
                    q=z.copy().go('E'*snack,'D'*11+'T'*n+'AA')
                    if not q.failed:yield q
def alternative(v,limit=0):
    table={}
    for x in firsts(v,limit):
        for sp in range(max(3,x.spirit),min(x.spirit+x.pts+1,6)):
            z=x.copy().stats(b=99,s=sp,order='ET')
            for cnt in (1,2,0,4):
                y=z.copy().go('AAAWWW','T'*min(2,cnt),'WW')
                if cnt>2:y.go('DDDTTAAA')
                if y.failed:continue
                for fly in (0,1,2,3):
                    a=y.copy().go('E'*fly,'WWWW')
                    if a.failed:continue
                    a.stats(b=99)
                    if not a.failed:
                        sig=(a.body,a.spirit,a.heart,a.shield,a.loot['rats'],a.loot['tails'],int(a.mana/180))
                        if sig not in table or table[sig].spent>a.spent:table[sig]=a
                    if a.mana>a.mx-270:break
    return table.values()
def opt(v,limit=0,inspect=False):
    out=[];raw=[]
    for z in alternative(v,limit):
        for barrel in (True,False):
            a=market(z,barrel,0)
            if not a:continue
            buy(a,[MANA,MANA,SWORD])
            if a.failed or a.sword<.8:continue
            a.go(A)
            if a.failed:continue
            a.go('T')
            if inspect and a.arrival:raw.append((a.arrival,a.failed,round(a.hp,1),int(a.bank()),a.body,a.spirit,z.loot['tails'],z.loot['rats'],a))
            if not a.failed and a.hp>2 and a.bank()>1500:out.append(a)
    if inspect:
        print('attempt',len(raw),len(out))
        for h in [0,4,5]:
            z=sorted((r for r in raw if r[2]>h and r[3]>1650),key=lambda a:a[0])
            print(h,[r[:-1]for r in z[:3]])
        if raw:print(min(raw,key=lambda z:z[0])[-1].keys)
    return out
def mix(v,limit=0):
    z=stock(v,limit)
    if z or limit>0:return z
    if not hasattr(v,'alt'):v.alt=opt(v)
    return v.alt
def simple(v):
    if v.lv((92,31),'C')>=11:
        z=court.early(v)
        if z:return z,'Stable'
    return sg.simple(v)
def install():
    mod.pvp=mix
if __name__=='__main__':
    import sys
    v=fc.view(sim.load_checkpoint(int(sys.argv[2]),sys.argv[1]))
    print('base',len(stock(v,0)))
    opt(v,0,True)
