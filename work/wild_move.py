"""In-memory movement alternatives for the 1x opening."""
from random import Random
from pathlib import Path
import json
import tas_forest_test as ft, tas_forest as f
from fast_forest import Trial, replay
from eight_head import Planner
def warm(s):
    z=Trial(s).run('WD')
    while True:
        x=z.copy().run('T')
        if x.failed or x.mana<20:return z
        z=x
def ego(s):
    for k in (1,2):
        z=Trial(s).run('WA'+'E'*k+'SS')
        if not z.failed and z.pts:
            yield z.stat(h=99,order='R')
def menu():
    records=(Path('../outputs')/'Ending3-ek0.jsonl').read_text().splitlines()
    return list(dict.fromkeys(json.loads(rec)['keys'] for rec in records[:88]))
MENU=menu()
def move(s):
    choices=(Trial(s).run(k) for k in MENU)
    return max((z for z in choices if not z.failed and z.low>2),key=lambda z:z.burns/(z.ticks+30),default=None)
def fit(z):
    return z.burns/(z.ticks+20) if z and not z.failed and z.low>=2 else 0
def run(n=0,mode='menu',seed=124,until=18,more=None,trace=False):
    s=ft.post_tutorial();rng=Random(seed)
    roll=lambda:round(rng.uniform(14,26))
    p=Planner();elapsed=0
    mark=0
    for i in range(240):
        if i<n:z=warm(s)
        else:z=move(s) if mode=='menu' else p.pick_late(s,52,21,7)[0]
        if more and i>=n:
            t=more(s,z)
            if t and fit(t)>fit(z):z=t
        if not z or z.failed:raise ValueError((i,n))
        s,z=replay(s,z.keys,roll)
        elapsed+=z.ticks/60+.15
        if trace and (i<=6 or i%10==0):print(i,z.keys,z.burns,int(elapsed),s['RodentAffinity'],f.level(s[f.RAT,'T']),f.level(s[f.FIRE,'E']))
        if s['RodentAffinity']>=until:
            print(n,mode,seed,i+1,int(elapsed),f.level(s[f.RAT,'T']),f.level(s[f.FIRE,'E']),flush=True)
            return s,elapsed
if __name__=='__main__':
    for n in (0,4,8,12,16,20,24,32,40):run(n)
import ten_first as tf,rapid_forest as rf
def east(s):
    q=tf.sc_first(s)
    if q:return q
    return tf.east_sc(s)
def compare(start,ht,seed=124,until=26):
    s=ft.post_tutorial();rng=Random(seed)
    roll=lambda:round(rng.uniform(14,26))
    p=Planner(first=ht,start=start);elapsed=0;sc=0;st=None
    for i in range(240):
        z,k=p.pick_late(s,52,21,7)
        if k=='scarecrow':
            sc+=z.ticks/60
            if st is None:st=(i,s['RodentAffinity'])
        s,z=replay(s,z.keys,roll)
        elapsed+=z.ticks/60+.15
        if s['RodentAffinity']>=until:
            print(start,ht,i+1,st,round(sc),round(elapsed),s['HandToHand'],flush=True);return s,elapsed
def shift(s,old):
    if not old or old.failed or not old.burns:return old
    baseline=old
    for _ in range(3):
        best=old;keys=old.keys
        x,y=(61,51)
        for j,k in enumerate(keys):
            pos=(x,y)
            if k in f.directions:
                dx,dy=f.directions[k];x+=dx;y+=dy;continue
            if j and keys[j-1]==k:continue
            if f.elements[pos]=='AltarGreen' and k!='R':variants=('R','')
            elif k=='E' and str(f.elements[pos]).startswith('Fireflies'):variants=('',)
            else:continue
            for a in variants:
                q=Trial(s).run(keys[:j]+a+keys[j+1:])
                if q.failed or q.hp<.15 or q.low<2 or q.ticks>=best.ticks:continue
                if (q.burns,q.tails,q.trained)==(baseline.burns,baseline.tails,baseline.trained):
                    best=q
        if best is old:break
        old=best
    return old

def check():
    s=ft.post_tutorial()
    rng=Random(124)
    rec=(Path('../outputs')/'Ending3-ek0.jsonl').read_text().splitlines()
    from collections import Counter
    save=Counter();count=Counter()
    for i in range(476):
        a=json.loads(rec[i]);z=Trial(s).run(a['keys'])
        if z.failed:print('failed',i,z.failed);break
        r=shift(s,z)
        if z.ticks>r.ticks:
            save[i//100]+=z.ticks-r.ticks;count[i//100]+=1
        s,_=replay(s,z.keys,lambda:round(rng.uniform(14,26)))
    print({k:v/60 for k,v in save.items()},count)
from sub_open import burn_first_stack
def reset_prefix(s):
    if f.level(s[f.RAT,'T'])<30:return
    for group in [10,7,6,5,4,3,2]:
        start='WD'+'AD'.join('T'*min(10-k,group) for k in range(0,10,group))+'AAESS'
        a=Trial(s).run(start)
        if not a.failed:return a
def direct(s):
    a=reset_prefix(s)
    if not a:return
    for m in (1,2,3):
        q=a.copy().stat(0,m,a.pts-m,'RE')
        for path in ('DSTSS','WWEDSSSTSS'):
            r=q.copy().run(path)
            if not r.failed:break
        if r.failed:continue
        for n in range(3):
            r.run('E')
            if r.failed:break
            yield from burn_first_stack(r.copy().run('DDDDDS'))
            if r.mana>=r.mx-10:break
def finesse(s,z):
    if s['RodentAffinity']>=26:return z
    return max([z,*direct(s)],key=fit)
