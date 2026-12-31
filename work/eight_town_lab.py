"""Offline progression between two chosen points in the story."""
import json,sys,time,random
import ten_run as tr, fast_city as fc, tas_chain_test as tt, sub_market as m, sub_swamp as sw
from collections import Counter
def run(lab,start,end='Ghost',seed=124,mode=0,**cfg):
    if '.' in start:
        tag,i=start.split('.')
        a=tt.load_checkpoint(int(i),tag)
    else:
        import gzip
        a=json.load(gzip.open(f'eight_town{start}.json.gz','rt',encoding='utf8'))
    o=json.load(open('../outputs/Ending3-tg0-pipeline.json'))['settings']
    o.update(cfg)
    tr.setup(**o)
    if mode:
        if mode>=64:
            import eight_town_sam
            eight_town_sam.fit(o['defense'],float(mode-64)/10)
        elif mode>=32: import eight_town_hats as ext
        elif mode>=16:import eight_town_carrots as ext
        elif mode>=8:import eight_town_more as ext
        else:import eight_town_late as ext
        if mode<64:ext.install(mode)
    rng=random.Random(seed);roll=lambda:round(rng.uniform(14,26))
    elapsed=Counter();counts=Counter();prev=None;st=time.time()
    for i in range(350):
        v=fc.view(a)
        z,k=tr.rs.town.play(v,o['va'],False)
        if not z:print("NO PLAN",i,k,flush=True);break
        if k!=prev and k=='Swamp':
            import gzip
            with gzip.open(f'eight_town{lab}sw.json.gz','wt',encoding='utf8') as fh:json.dump(a,fh)
        if k!=prev or not i%25 or k=='Swamp':
            print(i,k,z.pos,z.failed,z.heart,z.body,z.spirit,round(z.ticks/60),int(sum(elapsed.values())),v.skills['ManaKill'],v.skills['DefenseEfficiency'],v.skills['VillagerAffinity'],z.used[m.NECRO,'R'],round(time.time()-st,2),flush=True)
            prev=k
        if counts[k]>max(55,70 if k=='Town' else 5) or (k=='Swamp' and counts[k]>=16):break
        if k=='Town':
            counts['R']+=z.used[m.SAMURAI,'R'];counts['E']+=z.used[m.SAMURAI,'E']
        counts[k]+=1;elapsed[k]+=z.ticks/60
        tt.city_xp(a,v.rows,z,roll,True)
        if k==end:break
    import gzip
    with gzip.open(f'eight_town{lab}.json.gz','wt',encoding='utf8') as fh:json.dump(a,fh)
    print('cofarm',counts['R'],counts['E'])
    print(lab,int(sum(elapsed.values())),[(k,counts[k],int(t)) for k,t in elapsed.items()],k==end,round(time.time()-st,2),flush=True)
if __name__=='__main__':run(sys.argv[1],sys.argv[2],**json.loads(sys.argv[3].replace("'",'"')))
