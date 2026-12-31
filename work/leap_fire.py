"""Estimate the value of spending leftover mana for repeated firefly XP."""
from fast_forest import Trial
import tas_forest as f
from rapid_burn import replay
import tas_chain_test as tt
from collections import Counter
import csv,json,random
def improve(s,y,return_all=False):
    # At a three-stack, finish with T instead of E. Now additional E gives XP
    # only. Spend the extra level at the next altar as soon as possible.
    keys=y.keys
    opts=[]
    z=Trial(s)
    for i,k in enumerate(keys):
        if (f.elements[z.pos]=='Fireflies3' and keys[i-1]=='E' and z.used[z.pos,'E']==2 and
               not z.used[z.pos,'T'] and (not s['EatThem'] or z.eaten<2*s['EatThem'])):
            test=z.copy().run("T")
            for reps in range(1,10):
                test.run("E")
                if test.failed:break
                q=test.copy()
                for j in range(i+int(k=='E'),len(keys)):
                    if f.elements[q.pos]=='AltarGreen' and keys[j] in 'WASD' and q.pts:
                        q.run('R'*q.pts)
                        if not q.failed:q.run(keys[j:])
                        if not q.failed and q.heart>y.heart:
                            opts.append((q,z.pos,reps))
                        break
                    q.run(keys[j])
                    if q.failed:break
        z.run(k)
        if z.failed:break
    if return_all:return opts
    return min([y]+[q for q,p,r in opts],key=lambda u:u.ticks)
def test(label='opt124'):
    import tas_forest_test as ft
    s=ft.post_tutorial()
    rng=random.Random(124)
    roll=lambda:round(rng.uniform(14,26))
    counts=Counter()
    with open('../outputs/Ending3-'+label+'.jsonl') as data:
        for line in data:
            r=json.loads(line)
            if r['phase']>6:break
            y=Trial(s).run(r['keys'])
            if not y.failed:
                opts=improve(s,y,True)
                counts['tested']+=1
                if opts:
                    counts['extra_heart']+=1
                    q,p,rep=min(opts,key=lambda t:t[0].ticks)
                    if q.ticks<y.ticks:
                        counts['faster']+=1;counts['ticks']+=y.ticks-q.ticks
                        if counts['faster']<=2:print('example',r['loop'],r['kind'],p,rep,y.ticks,q.ticks,y.heart,q.heart)
            gl=f.level(s[f.GUARD,'R'])
            s,z=replay(s,r['keys'],roll)
            s['SpiritControl','xp']+=tt.ff_xp(z)
            s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
            if gl>=15 and z.talks:s['RodentCape']=1
    print(counts)
if __name__=='__main__':test()
