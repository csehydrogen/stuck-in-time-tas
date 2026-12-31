"""Offline-only route forecast. No desktop, real saves, game launch or game input.
Run python -B fast_sim.py --plan --seed 124 --label fast124
Negative seed fixes XP=20. A resume is a diagnostic segment, not a full run.
"""
from pathlib import Path
import argparse,csv,json,random,time
from collections import Counter,defaultdict
import tas_forest as f, tas_city as c, tas_chain_test as tt
import fast_forest as forest, fast_city as city,fast_castle as castle
import tas_late as late
import fast_training as tr
from tas_final_chain import advance
OUT=Path(__file__).resolve().parent.parent/'outputs'

def hms(t):
    s=round(t)
    return f'{s//3600}:{s//60%60:02d}:{s%60:02d}'

# Preserve phase IDs even when a loop is skipped or has to be repeated.
ORDER=('rats','fisher','scarecrow','critters','elder','guards','Potions','East','Sewer',
       'Forge','Caporal','Mana3','Priest','Return sewer','Town','SamuraiTalk','Samurai',
       'Swamp','NecroTalk','Ghost','Boxes','Fallback','Assassin','Chancellor','Altar','Finish')
PHASE={kind:i for i,kind in enumerate(ORDER,1)}
PHASE.update(west=5,Necro=18,Defense17=17,Castle=24)
PROFILE=dict(elder=True,rodent=18,critter=22,hand=9,weight=2,early=True,villager=14,sprint=True)

def select(a,elder,rodent,critter,hand,weight,early,villager,sprint):
    """Plan a single loop from current in-memory stats. No file or UI operations."""
    before=a['PlayerData']['HasPassword']
    vision=a['SkillsData']['Skills']['GhostVision']['Lvl']
    p=None
    if not before:
        s=f.parse(a)
        if s['RodentAffinity']<rodent:z,kind=f.farmstart(s),'rats'
        elif s['EatThem'] and s['HandToHand']>=hand and elder:
            z=None
            if s['CritterAffinity']>=critter:
                z=forest.elder_west(s)
                kind='elder'
                if not z:z,kind=forest.west(s),'west'
                if z and z.talks:kind='guards'
            if not z:z,kind=(tr.tails(s,weight) if weight else f.eastfarm(s)),'critters'
            if not z:z,kind=f.farmstart(s),'rats'
        elif s['EatThem'] and s['HandToHand']>=13 and s['CritterAffinity']<critter and (side:=f.eastfarm(s)):
            z,kind=side,'critters'
        else:z,kind=(forest.elder_pick if elder else forest.pick)(s)
        plan=dict(keys=z.keys)
    else:
        v=city.view(a)
        if not vision:
            z,kind=city.play(v,villager=villager,early=early)
        else:
            z,kind=castle.choose(v,sprint=sprint)
        if not z:raise ValueError(('No route',kind,a['StatsData']['LoopCounter']))
        if kind=='Stable':
            import fast_late
            pre=c._report(z)
            assert pre['ready']
            try:p=fast_late.choose(a,pre,diagnostic=True)
            except late.Budget:p=None
            if not p or not p.get('final'):
                alt=fast_late.prefix(a)
                if alt.get('ready') and alt['keys']!=pre['keys']:
                    try:p2=fast_late.choose(a,alt,diagnostic=True)
                    except late.Budget:p2=None
                    if p2 and (not p or p2.get('final') or p2['chancellor']/p2['seconds']>p['chancellor']/p['seconds']):
                        p=p2
                        z=c._simulate(a,alt['keys'])
            if p:
                j=p['_projection']
                kind='Finish' if p.get('final') else 'Altar'
                plan=p
            else:
                z.go('T'*pre['trial_kills'])
                assert not z.failed and z.used[c.CHANCELLOR,'T']
                kind='Chancellor'
                plan=dict(keys=z.keys)
        else:
            if kind=='Samurai' and z.used[c.SAMURAI,'R']:kind='SamuraiTalk'
            if kind=='East' and z.used[c.SEWER,'E']:kind='Sewer'
            if kind=='Swamp' and z.used[c.NECRO,'R']:kind='NecroTalk'
            if kind=='Fallback' and z.failed=='assassin deadline':
                z.keys=z.keys[:-1]
                z.failed=None
            plan=dict(keys=z.keys)
    assert plan['keys'] and set(plan['keys'])<=set('WASDTER')
    return z,kind,plan,p

def decide(a):
    z,kind,plan,p=select(a,**PROFILE)
    return dict(phase=PHASE[kind],name=kind,keys=plan['keys'],final=kind=='Finish',
                predicted_s=plan['seconds'] if p else round(z.ticks/60,3),
                checkpoints=plan.get('checkpoints',[]))

def forecast(label,seed=124,limit=1600,resume=None,wait=.75,capture=100,elder=False,rodent=17,critter=5,hand=11,weight=0,early=False,villager=14,sprint=False):
    assert label.isalnum() and label.isascii()
    city._paths.clear()
    rng=random.Random(seed)
    roll=20 if seed<0 else lambda:round(rng.uniform(14,26))
    if resume:
        src,n=resume.split('.')
        a=tt.load_checkpoint(int(n),src); rows=c.parse(a).rows
        elapsed=0
    else:
        a,rows=tt.initial()
        elapsed=56.255+1.32
    meter=tt.PlannerMeter()
    prefix=OUT/('Ending3-'+label)
    phases={};variants=defaultdict(dict);sums=defaultdict(Counter)
    prev='';begin=time.perf_counter()
    with prefix.with_suffix('.csv').open('w',encoding='utf-8-sig',newline='') as file, prefix.with_suffix('.jsonl').open('w',encoding='utf-8') as routes:
        for i in range(1,limit+1):
            state=a['PlayerData']
            before=state['HasPassword']
            meter.start()
            z,kind,plan,p=select(a,elder,rodent,critter,hand,weight,early,villager,sprint)
            ch=ac=0
            mark=[]
            if not before:s=f.parse(a)
            else:v=z.v
            if p:j=p['_projection']
            r=meter.records.get(kind,Counter())
            units=r['units'];prior=r['wall'];taps=r['taps']
            meter.record(kind,plan)
            r=meter.records[kind]
            typing=(r['units']-units)*.02
            ntaps=r['taps']-taps
            cost=r['wall']-prior
            if (i>1 and prev!=kind or capture and not i%capture) and capture:
                tt.save_checkpoint(a,i-1,elapsed,label)
            if not before:
                gl=f.level(s[f.GUARD,'R'])
                s,z=forest.replay(s,z.keys,roll)
                s['SpiritControl','xp']+=tt.ff_xp(z)
                s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
                if gl>=15 and z.talks:s['RodentCape']=1
                tt.update_forest(a,rows,s,z)
                if gl>=20 and z.talks and z.loot['booze']:state['HasPassword']=True
            else:
                ch=z.used[c.CHANCELLOR,'T'];ac=z.used[c.ASSASSIN,'T']
                if p is None:
                    tt.city_xp(a,rows,z,roll,True)
                    if z.used[city.ELDER,'R']:
                        a['SkillsData']['Skills']['PotionAffinity']['Lvl']=sum(v.lv(city.ELDER,'R')>=n for n in (8,20,35,47,56))
                else:
                    ch=j.nch;mark=j.checkpoints
                    if kind=='Finish':
                        assert j.fuse and f.level(j.f(c.NECRO,"S"))>=70 and {late.QUEEN,c.NECRO,c.CAPORAL,c.SAMURAI} <= j.bosses
                        assert j.love and late.KING in j.defeated and j.p==late.FIRE
                        assert p['keys'].endswith('E') and p['mana']>0 and p['hp']>0
                    else:advance(a,j.z,j,roll)
            seconds=p['seconds'] if p else z.ticks/60
            if not z.failed:
                assert (j.hp>0 and j.m>0) if p else (z.hp>0 and z.mana>0)
            b,sp,h=(j.b,j.s,j.h) if p else (z.body,z.spirit,z.heart)
            phase=phases.setdefault(kind,PHASE[kind])
            sub=variants[kind].setdefault(plan['keys'],len(variants[kind])+1)
            dur=seconds+typing+cost+wait
            elapsed+=dur
            if i%25==0 or prev!=kind or p:
                print(i,phase,kind,sub,'B/S/H',b,sp,h,'A/Ch',ac,ch,'at',j.p if p else z.pos,z.failed,'elapsed',hms(elapsed),'cpu',round(time.perf_counter()-begin,1),flush=True)
            prev=kind
            sums[kind].update(loops=1,game=seconds,input=typing,compute=cost,wait=wait,total=dur)
            data=dict(loop=i,phase=phase,kind=kind,variant=f'{phase:02d}v{sub:03d}',game_s=round(seconds,3),keys_s=round(typing,3),
                      compute_s=round(cost,4),wait_s=wait,elapsed_s=round(elapsed,2),elapsed=hms(elapsed),steps=len(plan['keys']),taps=ntaps,
                      Body=b,Spirit=sp,Heart=h,Assassin=ac,Chancellor=ch,end=z.failed or 'ok',HP=round(j.hp if p else z.hp,6),MP=round(j.m if p else z.mana,6))
            for skill in ['RodentAffinity','EatThem','HandToHand','CritterAffinity','SpiritControl','PotionAffinity','VillagerAffinity','ManaKill','GhostVision','MaxHealth','DefenseEfficiency','BodyControl']:
                data[skill]=a['SkillsData']['Skills'][skill]['Lvl']
            for k,point,action in [('FishSpeech',f.FISH,'R'),('ElderSpeech',f.ELDER,'R'),('SamuraiSpeech',c.SAMURAI,'R'),('PriestSpeech',c.PRIEST,'R'),('Rat',f.RAT,'T'),('Guard',f.GUARD,'R'),('Sewer',c.SEWER,'E'),('Necro',c.NECRO,'R'),('Smith',c.SMITH,'R'),('Caporal',c.CAPORAL,'R'),('Boxes',(92,31),'C'),('AssassinLv',c.ASSASSIN,'T'),('ChancellorLv',c.CHANCELLOR,'T')]:
                data[k]=f.level(rows[point][tt.ATTR[action]])
            if i==1:
                writer=csv.DictWriter(file,fieldnames=list(data))
                writer.writeheader()
            writer.writerow(data);file.flush()
            routes.write(json.dumps(dict(loop=i,phase=phase,kind=kind,variant=data['variant'],keys=plan['keys'],checkpoints=mark,talks=j.chats if p else 0,maps=j.research if p else 0,trial=j.z.get("trial_kills",0) if p else 0),separators=(',',':'))+'\n')
            if kind=='Finish':break
        complete=kind=='Finish'
        total=elapsed+(20 if complete else 0)
        result=dict(simulation_only=True,resume=resume,seed=seed,complete=complete,loops=i,phases=phases,variants={k:len(v) for k,v in variants.items()},sums=dict(sums),total_seconds=total,estimated=hms(total),intro=0 if resume else 57.575,end_allowance=20 if complete else 0)
        prefix.with_suffix('.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print('PROJECTION',label,seed,hms(total),complete,flush=True)
        return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--label',default='fast124');ap.add_argument('--seed',type=int,default=124)
    ap.add_argument('--limit',type=int,default=2400)
    ap.add_argument('--resume',help='synthetic checkpoint label.index')
    ap.add_argument('--capture',type=int,default=100)
    ap.add_argument('--elder',action='store_true')
    ap.add_argument('--rodent',type=int,default=17)
    ap.add_argument('--critter',type=int,default=5)
    ap.add_argument('--hand',type=int,default=11)
    ap.add_argument('--weight',type=int,default=0)
    ap.add_argument('--early',action='store_true')
    ap.add_argument('--villager',type=int,default=14)
    ap.add_argument('--sprint',action='store_true')
    ap.add_argument('--wait',type=float,default=.75)
    ap.add_argument('--plan',action='store_true',help='Run the selected numbered, adaptive route')
    args=vars(ap.parse_args())
    if args.pop('plan'):args.update(PROFILE)
    forecast(**args)
