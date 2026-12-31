"""Write route instructions from completed offline simulations."""
import csv,json,itertools,sys,collections
from pathlib import Path
from fast_sim import PHASE,OUT,hms
from tas_io import changes,apply_fake
P=[
('Rat training','Catch rats and burn them at the bonfire','RodentAffinity ≥ 18'),
('Fisherman','Talk to the Fisherman repeatedly','Fisherman R ≥ 11 and EatThem ≥ 1'),
('Scarecrow training','Use the Scarecrow up to 10 times','HandToHand ≥ 9'),
('Critter training','Hunt rats and critters in the east and burn the tails and rats together','CritterAffinity ≥ 22 and the western training route is open'),
('Western beasts','Get the key, trade three bats to the Elder for potions, collect wine and a shield, and defeat the western beasts','Complete at least one Guard R with wine'),
('Drunk Guard','Heal with fireflies and speak to the Guard with wine','Complete the wine conversation at Guard R ≥ 20 and set HasPassword = true'),
('Elder','Trade bats for potions and speak to the Elder','Elder R ≥ 20 or PotionAffinity ≥ 2'),
('Eastern route','Pass the wolves and beasts on the way to the city','A route allows at least one Sewer E'),
('Sewer entry','Buy potions and repeat Sewer E','Sewer E ≥ 10 and travel from the mine to the city is possible'),
('Blacksmith','Go through the mine and talk to the Blacksmith in the city','Blacksmith R ≥ 15. DirtyJokes unlocks at 10 and weapon upgrades at 15'),
('Corporal','Talk to the Corporal to recover mana on kills','Reach Corporal R 10, then 21, and ManaKill ≥ 2'),
('Further Corporal training','Increase mana recovery per kill by one level','Corporal R ≥ 31 and ManaKill ≥ 3'),
('Priest','Talk to the Priest to increase maximum HP','Priest R ≥ 7 and MaxHealth ≥ 1'),
('Sewer return','Enter the mine and repeat Sewer E','Sewer E ≥ 20 and travel from the city back to the mine is possible'),
('Villager training','Collect hats, return through the sewer and burn them at the bonfire','VillagerAffinity ≥ 14. Train elsewhere first if no route brings back at least two hats'),
('Samurai','Collect gold and potions in town and talk to the Samurai','Samurai R ≥ 12 and paid training is available'),
('Samurai defense training','Pay for repeated E actions worth 50 defense XP each','DefenseEfficiency ≥ 17'),
('Swamp and Hydras','Buy potions, a shield and boots. Restore mana with fire bats and pass both Hydras','A route allows at least one Necromancer R'),
('Necromancer','Cross the swamp and speak to the Necromancer','Necromancer R ≥ 10 and GhostVision ≥ 1'),
('Chancellor’s ghost','Wait for the assassination and speak to the ghost','Complete Ghost R after spending over 5,900 mana and set ChancelorGhostHasSpoken = true'),
('Crate passage','Invest in Heart and practice round trips through the crates before the Assassin','Go to phase 23 if the first kill is possible. Otherwise go to 22 if movement familiarity at (92,31) ≥ 25 or a round trip is impossible'),
('Assassin approach','Practice the shop and approach. Skip attacks that miss the deadline','Survive the first attack and spend at most 5,900 mana by the time it ends'),
('Assassin training','Kill the Assassin in time and repeat for 10 gold per extra kill when possible','Equipment allows one Chancellor kill in the castle. If only entry is possible and Assassin T ≥ 11, practice the castle approach too'),
('Castle Chancellor','Upgrade the weapon and repeat Chancellor kills to train combat familiarity and BodyControl','Test a finish at seven or more consecutive kills and ManaKill ≥ 2. Go straight to 26 if it succeeds'),
('Altar trips','If the finish fails in simulation, practice as many kills and altar visits as possible','Go to 26 when the new forecast succeeds. Return to 24 if the kill streak is too short. This phase is optional'),
('Ending 3','Alternate Chancellor kills and altar visits, then train speech, study maps, gather blood and four crystals, collect the Time Slug, key and wine, defeat the King and return to the bonfire','Reach Necromancer R ≥ 70, obtain love, defeat the King and press E at the bonfire with the slug. Finish with positive HP and mana'),
]
def read(name):
    prefix=OUT/('Ending3-'+name)
    s=json.loads(prefix.with_suffix('.json').read_text())
    assert s['complete'] and not s['resume']
    with prefix.with_suffix('.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    with prefix.with_suffix('.jsonl').open(encoding='utf-8') as f:routes=list(map(json.loads,f))
    assert len(rows)==len(routes)==s['loops']
    last='';seen={}
    for i,(r,k) in enumerate(zip(rows,routes),1):
        assert i==int(r['loop'])==k['loop'] and r['kind']==k['kind']
        phase=PHASE[r['kind']]
        vid='%02d'%phase+r['variant'][2:]
        r.update(phase=phase,variant=vid)
        k.update(phase=phase,variant=vid)
        assert set(k['keys'])<=set('WASDTER') and k['keys']==seen.setdefault(vid,k['keys'])
        assert apply_fake(last,changes(last,k['keys']))==k['keys']
        last=k['keys']
        if r['end']=='ok':assert float(r['HP'])>0 and float(r['MP'])>0
    assert routes[-1]['checkpoints'][-1]['name']=='Ending 3' and last.endswith('E')
    assert abs(sum(sum(float(r[k]) for k in ['game_s','keys_s','compute_s','wait_s']) for r in rows)+s['intro']+s['end_allowance']-s['total_seconds'])<1
    return s,rows,routes

def fmt(rows,key):
    vals=[int(r[key]) for r in rows]
    return str(min(vals)) if min(vals)==max(vals) else f'{min(vals)}~{max(vals)}'

def save_csv(name,data):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader();w.writerows(data)

def report(names):
    runs=[read(n) for n in names]
    s,rs,keys=runs[0]
    print('Verified',[(ss['seed'],ss['loops'],ss['estimated']) for ss,_,_ in runs])
    phases=[];programs={};segments=[]
    for i,(name,action,cond) in enumerate(P,1):
        rows=[r for r in rs if r['phase']==i]
        assert rows
        sec=sum(sum(float(r[k]) for k in ['game_s','keys_s','compute_s','wait_s']) for r in rows)
        phases.append({'Phase':i,'Loop':name,'Actions':action,'Advance when':cond,'Runs':len(rows),'Duration':hms(sec),'Cumulative':rows[-1]['elapsed'],'Heart':fmt(rows,'Heart'),'Distinct sequences':len(set(r['variant'] for r in rows))})
    for vid,items in itertools.groupby(zip(rs,keys),lambda pair:pair[0]['variant']):
        g=list(items); r,k=g[0];last=g[-1][0];i=r['phase'];name,action,cond=P[i-1]
        pid=programs.setdefault(k['keys'],len(programs)+1)
        idx=int(last['loop'])
        endstate='  '.join(f'{tag}={last[tag]}' for tag in ['RodentAffinity','HandToHand','CritterAffinity','Guard','ElderSpeech','Sewer','Smith','Caporal','PriestSpeech','VillagerAffinity','SamuraiSpeech','DefenseEfficiency','Necro','Boxes','AssassinLv','ChancellorLv'])
        segments.append({'Program':pid,'Phase':i,'Variant':vid,'Loop':name,'First loop':r['loop'],'Last loop':idx,'Consecutive runs':len(g),'Cumulative time':last['elapsed'],'Advance when':cond,'Next variant':rs[idx]['variant'] if idx<len(rs) else 'Ending','Final model state':endstate if i!=26 else 'Bonfire reached','In-game sequence':k['keys']})
    save_csv('Ending3-phase-table.csv',phases)
    save_csv('Ending3-programs.csv',segments)
    print('programs',len(programs),'segments',len(segments))
    return runs,phases,len(programs)
if __name__=='__main__':report(sys.argv[1:])
