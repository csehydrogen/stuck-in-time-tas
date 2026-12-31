"""Offline city screening with elapsed simulation time and a fresh RNG stream.

From working directory work, use a fresh process for each experiment:
    python -B -c "from ten_town_lab import run; run('sample1', test=1, va=14, defense=8, end='Assassin')"

Loads the pu0 synthetic checkpoint at the first sewer unlock, then applies
14 to 26 XP after each planned trip. Timing excludes inputs, loading and
planning. Use a full pipeline run from the tutorial for end-to-end estimates.
"""
from sub_market import *
import sub_sim as ss
import random,sys,json,time
from collections import Counter
from pathlib import Path
def run(label,start=663,tag='pu0',seed=124,end='Ghost',**kw):
    opt=json.loads(Path('../outputs/Ending3-pu0-pipeline.json').read_text(encoding='utf-8'))['settings']
    opt.update(kw)
    n=opt.pop('test',0)
    cfg=ss.setup(**opt)
    if n:
        import ten_town_combo as ext
        ext.install(n)
    a=tt.load_checkpoint(start,tag)
    rng=random.Random(seed);roll=lambda:round(rng.uniform(14,26))
    elapsed=Counter();counts=Counter();last='';st=time.time();mx=420
    for i in range(mx):
        v=fc.view(a)
        if a['PlayerData']['ChancelorGhostHasSpoken']:z,k=ss.rs.raid.simple(v)
        else:z,k=ss.rs.town.play(v,opt['va'],False)
        if k=='Stable':break
        if not z:raise ValueError((i,'None',k))
        if k!=last:
            if i:tt.save_checkpoint(a,i,sum(elapsed.values()),'village10'+label)
            print(i,k,z.heart,z.spirit,z.body,round(sum(elapsed.values())),round(time.time()-st,1),v.skills['ManaKill'],v.skills['VillagerAffinity'],flush=True)
        if i and i%25==0:print('tick',i,k,round(sum(elapsed.values())),round(time.time()-st,1),flush=True)
        last=k
        if counts[k]>110:break
        counts[k]+=1
        elapsed[k]+=z.ticks/60
        tt.city_xp(a,v.rows,z,roll,True)
        if k==end:
            tt.save_checkpoint(a,i+1,sum(elapsed.values()),'village10'+label);break
    print(label,seed,int(sum(elapsed.values())),[(k,counts[k],int(t)) for k,t in elapsed.items()],round(time.time()-st,1),flush=True)
if __name__=='__main__':run(sys.argv[1],**json.loads(sys.argv[2].replace("'",'"')))
