"""Offline chain diagnostic. Does not launch the game or access a live save.

Builds a synthetic tutorial boundary and feeds the keyboard planners
in-memory projections of XP. Flags and skill unlocks are inferred. Results
are model estimates only, never evidence of live progression or an ending.
Run python -B tas_chain_test.py --city-loops 250 --roll 20. Explicit
--capture indices export synthetic gzip JSON test fixtures beside this script.
With captures enabled, a newly reached 12-kill boundary is also saved.
Segment seconds count city time since the previous resume point, excluding UI.
"""
from pathlib import Path
from collections import Counter
from math import floor
import argparse, random, gzip, json
from time import perf_counter, process_time
import tas_forest as f
import tas_city as c
from tas_forest_test import post_tutorial

HERE = Path(__file__).resolve().parent
ATTR = dict(C='CXp',T='FXp',E='IXp',R='SXp')
SAMURAI = (67,66)

class PlannerMeter:
    """Profile offline decisions and count waits in tas_io.Game.enter at 20ms.

    No Game object is built. The caller supplies the already planned routes.
    Does not include display polling, save delays, retries or pressing GO.
    """
    def __init__(self):
        from tas_io import changes,apply_fake
        self.changes=changes
        self.apply_fake=apply_fake
        self.records={}
        self.last=''
        self.identical=0
        self.max_identical=0
    def start(self):
        self.wall=perf_counter()
        self.cpu=process_time()
    def record(self,phase,plan):
        cpu=process_time()-self.cpu
        wall=perf_counter()-self.wall
        counts=self.records.setdefault(phase,Counter())
        counts['plans']+=1
        counts['cpu']+=cpu
        counts['wall']+=wall
        counts['maxwall']=max(wall,counts['maxwall'])
        if not plan:return
        route=plan['keys']
        steps=self.changes(self.last,route)
        assert self.apply_fake(self.last,steps)==route
        self.last=route
        self.identical=0 if steps else self.identical+1
        self.max_identical=max(self.max_identical,self.identical)
        if not steps:return
        units=len(steps)+1
        for (key,ten),(nxt,next_ten) in zip(steps,steps[1:]):
            units+=int(key==nxt or key=='BACK' or next_ten!=ten)
            units+=int(ten and not next_ten)
        counts['edits']+=1
        counts['units']+=units
        counts['taps']+=len(steps)
        counts['max_units']=max(units,counts['max_units'])
    def report(self):
        for phase,r in self.records.items():
            print('Meter',phase,dict(r),'input seconds',round(r['units']*.02,2),flush=True)
        r=sum(self.records.values(),Counter())
        print('Meter sums',r['plans'],'plans',round(r['cpu'],3),'CPU s',round(r['wall'],3),
              'wall s',r['edits'],'edits',r['taps'],'taps',round(r['units']*.02,2),
              'input s. Longest identical streak',self.max_identical,flush=True)

def initial():
    """Construct the projections' input model entirely in memory.

    The tutorial XP sample is fixed. Unknown crossing XP starts at zero.
    Only fields used by the planners are modeled. This is not a game save.
    """
    start = post_tutorial()
    names = (*f.SKILLS, 'RodentCape', 'BeastAffinity', 'VillagerAffinity',
             'DefenseParry', 'GhostVision', 'ChancellorsGold')
    skills = {name: dict(Lvl=start[name], Xp=start[name, 'xp'], NextLvlXp=150)
              for name in names}
    a = {
        'PlayerData': dict(HasPassword=False, ChancelorGhostHasSpoken=False,
                           EndCristal01=False, MountainMapResearch=0, DefenseParry=.5,
                           Body=1, Spirit=1, Heart=0, CurrentHealth=4,
                           CurrentMaxHealth=24, FirefliesInteracted=7),
        'StatsData': {'LoopCounter': 0},
        'SkillsData': {'Skills': skills},
        'ActionListData': [],
        'TerrainData': [],
        'ElementData': [],
    }
    # Each position has one authoritative XP row. Keep references to the same
    # objects so simulated gains appear on the next planner read.
    rows = {}
    for pos, element in f.elements.items():
        row = dict(X=pos[0], Y=pos[1], Xtra=0, TT=0, Xplor=0)
        for action, field in ATTR.items():
            row[field] = start[pos, action]
        rows[pos] = row
        a['ElementData' if element else 'TerrainData'].append(row)
    assert f.parse(a) == start
    return a, rows

def update_forest(a,rows,s,z):
    for p,k in z.x:rows[p][ATTR[k]]=s[p,k]
    for k,v in a['SkillsData']['Skills'].items():
        v['Lvl']=s[k]
        if 'Xp' in v:
            v['Xp']=s[k,'xp']-f.skillxp(s[k]) if s[k,'xp'] else 0
            v['NextLvlXp']=floor(150*(1+s[k]**1.2))
    a['StatsData']['LoopCounter']+=1

def ff_xp(z):
    # One first bite per visited stack. Repeated healing on depleted stacks
    # leaves GainsLife set but resets the Spirit Control XP quantity to zero.
    return .3334*sum(k=='T' and n>0 and (f.elements.get(p) or '').startswith('Fireflies')
                     for (p,k),n in z.used.items())

def forest_stage(a,rows,roll,spirit=False,meter=None):
    s=f.parse(a)
    elapsed=0
    prev=''
    for i in range(800):
        if meter:meter.start()
        out=f.choose(a)
        if meter:meter.record('forest',out)
        assert out and out['phase']=='forest' and out['keys']
        before=f.level(s[f.GUARD,'R'])
        s,z=f.replay(s,out['keys'],roll)
        if spirit:
            s['SpiritControl','xp']+=ff_xp(z)
            s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
        if prev!=out['action']:
            print('forest',i+1,out['action'],round(elapsed),'s',flush=True)
            prev=out['action']
        elapsed+=z.ticks/60
        # Infer the first cape unlock. Neither it nor HasPassword is observed.
        if z.talks and before>=15:s['RodentCape']=1
        update_forest(a,rows,s,z)
        if before>=20 and z.talks and z.loot['booze']:
            print('INFER HasPassword after guard S20 + a wine visit',i+1,round(elapsed),'s',
                'Rodent',s['RodentAffinity'],'Critter',s['CritterAffinity'],
                'HandToHand',s['HandToHand'],'EatThem',s['EatThem'],flush=True)
            a['PlayerData']['HasPassword']=True
            assert f.choose(a) is None
            return elapsed
    raise AssertionError('Forest projection did not reach password condition.')

def city_xp(a,rows,z,roll,spirit=False):
    """Apply sampled XP only for actions completed by the city model.
    The planned route uses conservative 14 rolls within each loop.
    """
    for (p,k),n in z.used.items():
        if not n:continue
        v=rows[p][ATTR[k]]
        for j in range(n):
            amount=roll() if callable(roll) else roll
            v+=amount*(1 if j else 3)/(1+f.level(v)//10/3 if k=='R' else 1)
        rows[p][ATTR[k]]=v
    sk=a['SkillsData']['Skills']
    for p,k,thresholds in [(c.SMITH,'DirtyJokes',(10,21,32,43,55)),
                           (c.CAPORAL,'ManaKill',(10,21,31,41,52)),
                           (SAMURAI,'Medicine',(10,19,31,42,54)),
                           (c.PRIEST,'MaxHealth',(7,17,28,37,46,55)),
                           (c.NECRO,'GhostVision',(10,21,32,43,53))]:
        if z.used[p,'R']:
            # Approximation. Tile inspection may grant a threshold buff before
            # the next loop. This is not a measured UnlockStory event.
            lv=f.level(rows[p]['SXp'])
            n=sum(lv>=t for t in thresholds)
            if n>sk[k]['Lvl']:
                sk[k]['Lvl']=n
                print('INFER',k,n,'from',p,lv,flush=True)
    if z.used[c.GHOST,'R'] and z.spent>=5900 and sk['GhostVision']['Lvl'] and not z.failed:
        a['PlayerData']['ChancelorGhostHasSpoken']=True
        print('INFER ChancelorGhostHasSpoken from late conversation',flush=True)
    # Single kills on the old man and the priest, repeatable at the Chancellor.
    body=(120*z.used[c.CHANCELLOR,'T']+20*z.used[f.ELDER,'T']+
          50*z.used[c.PRIEST,'T']+100*z.used[SAMURAI,'T'])
    awards=Counter(BodyControl=body,SpiritControl=ff_xp(z) if spirit else 0)
    # No skill gain from passively absorbing damage with a shield (1161).
    # 999: the city model records paid practice only, starting at speech 12.
    if z.used[SAMURAI,'E'] and f.level(rows[SAMURAI]['SXp'])>=12:
        awards['DefenseEfficiency']+=50*z.used[SAMURAI,'E']
    # 236, 239: four distinct Caporal fights in one loop grant rising XP.
    awards['DefenseParry']+=sum((5,20,80,400)[:z.used[c.CAPORAL,'T']])
    # City model tracks actual base XP awarded per hat, tail or rat.
    awards.update(getattr(z,'burned',{}))
    for k,amount in awards.items():
        if amount:
            v=sk[k]
            xp=f.skillxp(int(v['Lvl']))+v['Xp']+amount
            v['Lvl']=f.skilllevel(xp)
            v['Xp']=xp-f.skillxp(v['Lvl'])
            v['NextLvlXp']=floor(150*(1+v['Lvl']**1.2))
    parry=sk['DefenseParry']['Lvl']
    a['PlayerData']['DefenseParry']=.5+.4*parry/(parry+20)
    a['StatsData']['LoopCounter']+=1

def checkpoint_path(index,label=''):
    if label and (not label.isalnum() or not label.isascii()):raise ValueError(label)
    return HERE/f"tas_chain_{label+'_' if label else ''}{int(index)}.json.gz"

def save_checkpoint(a,index,elapsed,label=''):
    if not isinstance(index,int) or not 0<index<=100000:raise ValueError(index)
    path=checkpoint_path(index,label)
    doc=dict(synthetic=True,city_loops=index,segment_seconds=elapsed,
             note='Inferred fields, not a game save. Offline planner diagnosis only.',state=a)
    payload=gzip.compress(json.dumps(doc,separators=(',',':')).encode(),compresslevel=3)
    path.write_bytes(payload)
    print('Synthetic checkpoint',path.name,flush=True)

def load_checkpoint(index,label=''):
    doc=json.loads(gzip.decompress(checkpoint_path(index,label).read_bytes()))
    assert doc['synthetic'] and doc['city_loops']==int(index)
    return doc['state']

def city_stage(a,rows,roll,limit,interval=20,spirit=False,capture=(),offset=0,label='',meter=None):
    sec=0
    prev=None
    counter=Counter()
    failures=Counter()
    times=Counter()
    hearts=Counter()
    def breakdown():
        for stage,n in counter.items():
            print(stage,n,'loops,',round(times[stage]),'s, mean',round(times[stage]/n,1),
                  's, mean Heart',round(hearts[stage]/n,2),flush=True)
    peak_keys=0
    peak_seconds=0
    stagnant=0
    last=None
    endpoint=None
    same_target=0
    for i in range(limit):
        if meter:meter.start()
        v=c.parse(a)
        result=c.choose(v)
        if meter:meter.record('city',result)
        if result is None:
            check=c.castle_prefix(v)
            print('MODEL castle prefix',offset+i+1,round(sec),'s',
                  {k:check.get(k) for k in ('ready','stable','trial_kills','failure')})
            if capture and check.get('stable') and i and offset+i not in capture:
                save_checkpoint(a,offset+i,sec,label)
            print('Max route',peak_keys,'keys. Longest simulated loop',peak_seconds,'s')
            breakdown()
            return sec
        assert result['keys'],result
        z=c._simulate(v,result['keys'])
        action=result['action']
        counter[action]+=1
        if isinstance(z,c.Run):
            city_xp(a,rows,z,roll,spirit)
        else:
            s,z=f.replay(v.s,result['keys'],roll)
            update_forest(a,rows,s,z)
        sec+=z.ticks/60
        times[action]+=z.ticks/60
        hearts[action]+=z.heart
        if offset+i+1 in capture:save_checkpoint(a,offset+i+1,sec,label)
        peak_keys=max(peak_keys,len(z.keys))
        peak_seconds=max(peak_seconds,round(z.ticks/60,2))
        if z.failed:failures[z.failed,z.pos]+=1
        signature=action,z.pos,z.failed,len(z.keys)
        stagnant=stagnant+1 if signature==last else 0
        last=signature
        target=(action,z.pos) if z.failed else None
        same_target=same_target+1 if target and target==endpoint else int(bool(target))
        endpoint=target
        if same_target in (60,120,240,360,500):
            print('WATCH',same_target,'consecutive failed approaches to',target,
                  'last failure',z.failed,'arrival',getattr(z,'arrival',None),
                  'HP',round(z.hp,1),'mana',round(z.mana,1),'Spirit Control',
                  v.skills['SpiritControl'],flush=True)
        if prev!=action or not i%interval or stagnant in (20,50,100):
            print('city',offset+i+1,action,round(sec),'s',len(z.keys),'keys',z.pos,z.failed,
                  'mine',v.lv(c.MINE,'E'),'sewer',v.lv(c.SEWER,'E'),
                  'H2H',v.skills['HandToHand'],'critter',v.skills['CritterAffinity'],
                  'villager',v.skills['VillagerAffinity'],'BC',v.skills['BodyControl'],
                  'SC',v.skills['SpiritControl'],'H',z.heart,
                  'CP',v.lv(c.CHANCELLOR,'T'),'kills',z.used[c.CHANCELLOR,'T'],
                  'repeated endpoint',stagnant,flush=True)
            prev=action
        if stagnant==120 and z.failed:
            print('POSSIBLE STALL. Same terminal position, failure and length for 121 loops.',flush=True)
    print('City sample ended. No completion inference.',dict(counter),failures.most_common(8),flush=True)
    print('Max route',peak_keys,'keys. Longest simulated loop',peak_seconds,'s')
    breakdown()
    return sec

def run(mode,limit,interval=20,spirit=False,capture=(),resume=0,label='',base_label=None,meter=None):
    """Return the in-memory test fixture after at most limit projected city loops."""
    rng=random.Random(124)
    roll=(lambda:round(rng.uniform(14,26))) if mode=='random' else int(mode)
    if resume:
        a=load_checkpoint(resume,label if base_label is None else base_label)
        rows=c.parse(a).rows
    else:a,rows=initial()
    print('OFFLINE. Inferred XP, unlocks and durations only. No game validation.',flush=True)
    print('Model first-bite SpiritControl XP',spirit)
    start=0 if resume else forest_stage(a,rows,roll,spirit,meter)
    sec=city_stage(a,rows,roll,limit,interval,spirit,capture,resume,label,meter)
    if meter:meter.report()
    print('Modeled seconds excluding UI',round(start+sec),'through sampled loops')
    return a

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--roll',choices=['14','20','26','random'],default='20')
    args.add_argument('--city-loops',type=int,default=850)
    args.add_argument('--spirit',action='store_true',help='Infer Spirit Control XP on first firefly bites')
    args.add_argument('--interval',type=int,default=20)
    args.add_argument('--capture',type=int,nargs='*',default=[])
    args.add_argument('--resume',type=int,default=0)
    args.add_argument('--label',default='')
    args.add_argument('--meter',action='store_true',help='Count offline input costs and planner CPU')
    args.add_argument('--base-label',help='Source checkpoint series if different from capture label')
    cfg=args.parse_args()
    run(cfg.roll,cfg.city_loops,cfg.interval,cfg.spirit,cfg.capture,cfg.resume,cfg.label,cfg.base_label,
        PlannerMeter() if cfg.meter else None)
