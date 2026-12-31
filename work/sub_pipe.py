"""Offline keystroke timing with an independent 20 XP forecast during playback.

Launches no game. Advance the simulator twice from the same boundary. First
assume average rolls to prepare edits. Then use the measured simulated state
after the loop to make an entirely new choice, repairing any wrong prediction.
No input is sent. Assumes an editable next list and a manual GO with .15s gap.
"""
import csv,json,random,time,copy,contextlib,io,argparse
from pathlib import Path
import sub_sim, rapid_sim as rs
import tas_chain_test as tt,tas_city as c, tas_forest as f, fast_city as city
from tas_io import changes,apply_fake
def units(old,new):
    edit=changes(old,new)
    assert apply_fake(old,edit)==new
    if not edit:return 0
    n=len(edit)+1
    for (k,t),(nxt,t1) in zip(edit,edit[1:]):
        n+=int(k==nxt or k=='BACK' or t!=t1)
        n+=int(t and not t1)
    return n
def ready_part(now,q,seconds,period):
    """Stop after a full keypress, keeping a one-second reserve for key release."""
    n=int(seconds/period)-2
    if n<=0:return now,0
    steps=changes(now,q)
    used=0;prior=None
    for i,(k,t) in enumerate(steps):
        if prior:
            a,b=prior
            used+=int(a==k or a=='BACK' or b!=t)+int(b and not t)
        used+=1
        if used>n:
            staged=apply_fake(now,steps[:i])
            if not staged:return now,0
            return staged,units(now,staged)*period
        prior=k,t
    return q,units(now,q)*period

def preview(a,z,plan,p):
    b=dict(a)
    b['SkillsData']=copy.deepcopy(a['SkillsData'])
    b['StatsData']=a['StatsData'].copy()
    b['PlayerData']=a['PlayerData'].copy()
    for key in ('TerrainData','ElementData'):b[key]=[r.copy() for r in a[key]]
    rows=c.parse(b).rows
    if not b['PlayerData']['HasPassword']:
        s=f.parse(b);gl=f.level(s[f.GUARD,'R'])
        s,x=rs.wild.replay(s,z.keys,20)
        s['SpiritControl','xp']+=tt.ff_xp(x)
        s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
        if gl>=15 and x.talks:s['RodentCape']=1
        tt.update_forest(b,rows,s,x)
        if gl>=20 and x.talks and x.loot['booze']:b['PlayerData']['HasPassword']=True
    elif p is None:
        x=z.copy()
        x.v=city.view(b)
        tt.city_xp(b,rows,x,20,True)
        if x.used[city.ELDER,'R']:
            b['SkillsData']['Skills']['PotionAffinity']['Lvl']=sum(x.v.lv(city.ELDER,'R')>=n for n in (8,20,35,47,56))
    else:return None
    return b
def stage(label,seed,settings,limit=1300,period=.020,wait=.15):
    cfg=sub_sim.setup(**settings)
    original=rs.select
    entries=[]
    old=''
    prepared=''
    def ahead(a,*args,**kwargs):
        nonlocal old,prepared
        t=time.perf_counter()
        z,kind,plan,p=original(a,*args,**kwargs)
        measured=time.perf_counter()-t
        now=plan['keys']
        duration=p['seconds'] if p else z.ticks/60
        pending=units(prepared,now)
        row=dict(loop=len(entries)+1,kind=kind,elapsed_s=duration,check_s=measured,match=prepared==now,
                 sequential=units(old,now)*period,repair=pending*period,prepare=0,predict_s=0,wait_s=wait)
        old=now;prepared=now
        if kind!='Finish':
            t=time.perf_counter()
            # Preview does not get access to the sequence of future random rolls.
            with contextlib.redirect_stdout(io.StringIO()):
                shadow=preview(a,z,plan,p)
                if shadow:
                    q=original(shadow,*args,**kwargs)[2]['keys']
                    budget=units(now,q)*period
                    if time.perf_counter()-t+budget+1<duration:
                        prepared=q;row['prepare']=budget
                    elif duration>time.perf_counter()-t+1.2:
                        prepared,row['prepare']=ready_part(now,q,duration-(time.perf_counter()-t)-1,period)
                        assert row['prepare']<=duration
            row['predict_s']=time.perf_counter()-t
        row['total_s']=duration+measured+pending*period+wait
        entries.append(row)
        return z,kind,plan,p
    rs.select=ahead
    try:data=rs.forecast(label,seed=seed,capture=100,wait=wait,limit=limit,**cfg)
    finally:rs.select=original
    doc={k:sum(r[k] for r in entries) for k in entries[0] if k not in ('loop','kind')}
    doc.update(complete=data['complete'],seed=seed,settings=settings,count=len(entries),activation=wait,
               keystroke=period,assumed_xp=20,menu=data['intro'],ending=data['end_allowance'])
    doc['total_s']+=doc['menu']+doc['ending']
    doc['estimate']=rs.hms(doc['total_s'])
    doc['sequential_s']=doc['total_s']-doc['repair']+doc['sequential']
    doc['sequential_hms']=rs.hms(doc['sequential_s'])
    prefix=rs.OUT/('Ending3-'+label+'-pipeline')
    with prefix.with_suffix('.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(entries[0]))
        w.writeheader();w.writerows(entries)
    prefix.with_suffix('.json').write_text(json.dumps(doc,indent=2),encoding='utf-8')
    print('STAGED',label,doc['estimate'],doc['sequential_hms'],doc['complete'])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('label')
    ap.add_argument('seed',type=int)
    settings=dict(rod=58,crit=18,hand=8,first=5,begin=17,forest=2,rate=2,after=50,west=1,med=0,va=14,hp=1,defense=16,market=1,castle=2,swamp=1,early=0,east=2,pa=2,mk=4,prep=0,delay=3,upgrade=99,talk=0,cofarm=0,crates=0,fresh=0,trim=0,village=0)
    for k,val in settings.items():ap.add_argument('--'+k,type=int,default=val)
    o=vars(ap.parse_args())
    stage(o.pop('label'),o.pop('seed'),o)
