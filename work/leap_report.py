"""Recheck and compare the offline 1x order experiments."""
import csv,json,statistics,itertools
from pathlib import Path
from fast_report import read,save_csv,P
from rapid_sim import OUT,hms
ROOT=Path(__file__).resolve().parent
def sumrow(g):
    return sum(float(r[k]) for k in ('game_s','keys_s','compute_s','wait_s') for r in g)
def info(n):
    return json.loads((OUT/f'Ending3-{n}.json').read_text(encoding='utf8'))
def uses(n):
    return (ROOT/(n+'.log')).read_text(encoding='utf8').count('Firefly XP')
def main():
    names=[124,42,731]
    runs=[read('order'+str(i)) for i in names]
    med=round(statistics.median(a['total_seconds'] for a,b,c in runs))
    doc=['# Stuck in Time | Ending 3 route order experiments','',
    f'The median estimated finish at normal speed across three seeds was **{hms(med)}**, leaving {hms(med-43200)} to cut for a 12-hour finish. All three runs were training in the crate passage before the Assassin at 12 hours.','',
    '| Seed | Previous | New route | Time saved | Loops | Gameplay | At 12 hours |','|---|---:|---:|---:|---:|---:|---|']
    for i,(a,b,c) in zip(names,runs):
        old=info('opt'+str(i))
        assert next(r for r in b if float(r['elapsed_s'])>=43200)['phase']==21
        assert c[-1]['checkpoints'][-1]['name']=='Ending 3'
        doc.append(f"| {i} | {old['estimated']} | {a['estimated']} | {hms(round(old['total_seconds'])-round(a['total_seconds']))} | {a['loops']} | {hms(sum(float(r['game_s']) for r in b))} | Crate passage |")
    a,b,c=runs[0]
    doc+=['','## New route order','',
    'Cumulative time stops at the bonfire. The overall total includes another 20 seconds for the ending. The median improved by 37 minutes 38 seconds.','', 'The table uses seed 124 and keeps the original phase numbers. Repeated phases indicate training at separate points in the run.','',
    '| Order | Phase | Task | Advance when | Duration | Cumulative |','|---:|---:|---|---|---:|---:|']
    override={
        1:'Reach RodentAffinity 23 and open the Scarecrow route',
        2:'Unlock EatThem 1 by talking to the Fisherman',
        3:'Approach the Scarecrow from the east and reach HandToHand 11',
        4:['Visit the Fisherman at RodentAffinity 46','Reach RodentAffinity ≥ 56 and CritterAffinity ≥ 21'],
        10:['Unlock DirtyJokes at Blacksmith R 10','Unlock upgrades at Blacksmith R 15'],
        11:['Learn ManaKill 1 at Corporal R 10','Learn ManaKill 2 at Corporal R 21'],
        12:['Learn ManaKill 3 at Corporal R 31','Learn ManaKill 4 at Corporal R 41'],
        15:'Reach VillagerAffinity 14',
        17:'Reach DefenseEfficiency 19',
        21:'The first Assassin kill costs at most 5,900 total mana',
        23:'The Chancellor can be killed in the castle',
        24:'The forecast reaches the bonfire after Chancellor kills and altar upgrades'}
    groups=[]
    for j,(num,block) in enumerate(itertools.groupby(b,key=lambda r:r['phase']),1):
        g=list(block)
        label,_,cond=P[num-1]
        cond=override.get(num,cond)
        if isinstance(cond,list):cond=cond.pop(0)
        doc.append(f"| {j} | {num} | {label} × {len(g)} | {cond} | {hms(sumrow(g))} | {g[-1]['elapsed']} |")
        groups.append(dict(Order=j,Phase=num,Task=label,Start=g[0]['loop'],End=g[-1]['loop'],Runs=len(g),Goal=cond,Duration=hms(sumrow(g)),Cumulative=g[-1]['elapsed']))
    save_csv('Ending3-order-phases.csv',groups)
    doc+=['','## Repeat rewards and route requirements','',
    '* On a tile with three fireflies, press E twice, then T. Each further E gives 75 base XP with no mana recovery. In separate tests of the first 648 loops from the previous seed 124 route, 75 allowed extra Heart at the next altar and 45 ran faster. The 45 improvements totaled 47 seconds. These isolated gains are excluded from the full run total.',
    '* After unlocking EatThem, press T once and E twice on the same tile, then repeat T to heal using the remaining mana. Western beast training already used this method.',
    '* R can collect gold from a defeated villager up to seven times per villager. The table compares routes with and without collecting just enough extra gold for an upgrade.',
    '* The Guard gives the password at speech familiarity 20. Wine cuts the base conversation cost from 1,500 to 200, so this route brings wine too.',
    '* With normal map movement, the search found no way into the city without the password or to the Assassin before speaking to the ghost. Tests found no repeat rewards after exhausting rats, tails or the Scarecrow.','',
    '## Full runs for seed 124','',
    '| Trial | Time |','|---|---:|']
    for label,n in [('Previous plan','opt124'),('Two stages of Scarecrow training and a later Fisherman visit','leapG'),('Eastern Scarecrow approach, later Fisherman visit, ManaKill 4 and DefenseEfficiency 19','order124'),('New plan with extra gold from defeated villagers','orderTrade'),('Previous plan with extra firefly XP','eetEarly'),('New plan with extra firefly XP','eet124')]:
        ss,rr,kk=read(n)
        doc.append(f"| {label} | {ss['estimated']} |")
    doc+=['',f"The planner chose extra firefly XP {uses('eetEarly')} times in the previous order and {uses('eet124')} times in the new order. Planning time varies and counts toward the total, so differences of a few seconds may be noise.",'',
    '## Scope and files','',
    'The simulations used post-tutorial observations and three random seeds for familiarity gains. Estimates include 57.575 seconds of setup, 60 ticks per second at normal speed, 20 ms between inputs, a 0.75-second wait per loop, planning time and 20 seconds for the ending. The last action is E at the bonfire to burn the slug after defeating the King. The simulation used no developer cheats, speed boosts, save swaps or clicks.',
    '',f"Western beast training left as little as {min(float(r['HP']) for _,rows,_ in runs for r in rows if r['end']=='ok'):.3f} HP. Live damage, save delays, missed keys and retries remain unverified. These experiments left the live TAS and saves unchanged.",
    '','* [12 routes for seed 124](Ending3-order-trials.csv)','* [Phases and transition conditions](Ending3-order-phases.csv)','* [Key sequences and checkpoints for seed 124](Ending3-order124.jsonl)','* [Loop forecasts for seed 124](Ending3-order124.csv)','* [Route simulator](../work/leap_sim.py)','',
    'Run this command from the work folder.','',
    '~~~powershell','python -B leap_sim.py --label verify124 --seed 124 --split 14 --hand1 0 --second 23 --fish 46 --method 1 --city 12 --town 14 --capture 100','~~~']
    (OUT/'Ending3-route-order.md').write_text('\n'.join(doc)+'\n',encoding='utf8')
    print('Verified',len(runs),len(groups),med)
if __name__=='__main__':main()
