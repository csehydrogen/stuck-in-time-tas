"""Build a stage report and preserve the inputs needed to replay each forecast."""
from sub_audit import *
from statistics import median
from shutil import copyfile
from datetime import timedelta
from pathlib import Path
def describe(kind,r,cfg):
    roles={
      'rats':('Hunt and burn rats','Rodent Affinity %s'%r['RodentAffinity']),
      'scarecrow':('Scarecrow training','Hand to Hand %s'%r['HandToHand']),
      'critters':('Eastern rats and critters','Visit the Fisherman at Rodent Affinity 46' if r['EatThem']=='0' else 'Reach Rodent Affinity %d, Critter Affinity %d and Hand to Hand 8'%(cfg['rod'],cfg['crit'])),
      'fisher':('Fisherman','Reach conversation level 11 to learn Eat Them'),
      'elder':('Elder and potions','Reach Potion Affinity 2 with enough HP and mana to reach the guards'),
      'guards':('Wine and guards','Start at conversation level 20 or higher and talk to the guard with wine'),
      'East':('Eastern route training','Build movement familiarity until the route allows at least one E at the sewer'),
      'Sewer':('First city visit','Reach sewer interaction level 10'),
      'Caporal':('Talk to the Caporal','Reach Mana Kill %s'%r['ManaKill']),
      'Forge':('Talk to the Blacksmith','Reach conversation level %s'%r['Smith']),
      'Mana3':('Upgrade Mana Kill','Reach Mana Kill %s'%r['ManaKill']),
      'Priest':('Talk to the Priest','Reach conversation level 7 to raise maximum HP'),
      'Return sewer':('Practice the sewer return','Reach sewer interaction level 20'),
      'Town':('Burn villager hats','Reach Villager Affinity %d'%cfg['va']),
      'SamuraiTalk':('Talk to the Samurai','Reach conversation level 12'),
      'Samurai':('Defense training','Reach Defense Efficiency %d'%cfg['defense']),
      'NecroTalk':('Swamp and Necromancer','Reach conversation level 10 to learn Ghost Vision'),
      'Swamp':('Swamp training','Find a route that reaches the Necromancer and allows a conversation'),
      'Ghost':("Chancellor's ghost",'Talk to the ghost after spending over 5,900 mana'),
      'Boxes':('Castle crates and trading','Check whether a detour via two villagers still allows an Assassin kill within 5,900 mana'),
      'Assassin':('Assassin','Find a route that buys equipment and potions and defeats the Chancellor'),
      'Chancellor':('Chancellor and altar','Sustain repeated kills and altar visits and pass the full final route simulation'),
      'Finish':('Ending 3','Reach Necromancer conversation level 70, defeat four bosses, collect four crystals and the Time Slug, win love, defeat the King and press E at the bonfire')}
    return roles[kind]
def report(names):
    batch={name:read(name) for name in names}
    options=[names[i:i+3] for i in range(0,len(names),3)]
    tm=lambda name:batch[name][3]['total_s']
    group=min(options,key=lambda g:(max(map(tm,g)),median(map(tm,g))))
    best=min(group,key=tm)
    r,k,p,d,j=batch[best]
    dst=OUT/'Ending3-under12'
    dst.mkdir(exist_ok=True)
    for n in group:assert batch[n][3]['settings']==d['settings']
    (dst/'policy.json').write_text(json.dumps(d['settings'],indent=2),encoding='utf-8')
    a=['# Stuck in Time Ending 3 at normal speed','',
      'We compared three routes on the same three seeds and ranked them by their slowest run. The recommended route took **%s** at best, **%s** at the median and **%s** at worst.'%(d['estimate'],hms(median(map(tm,group))),hms(max(map(tm,group)))),'',
      'These offline simulations start from an archived tutorial log, with unrecorded movement familiarity set to zero. We did not launch the game, edit saves or change the live TAS executable.','',
      '## Results for the same three seeds','',
      '| Route | Seed 124 | Seed 42 | Seed 731 | Under 12 hours |','|---|---:|---:|---:|---:|']
    labels={'ps':'Split rat training and crate practice','pt':'Shorter guard conversations and a new firefly order','pu':'Faster potion trades in town and alternate swamp routes'}
    for g in options:
        name=labels[g[0][:2]]+(' (recommended)' if g==group else '')
        assert [batch[n][3]['seed'] for n in g]==[124,42,731]
        a+=['| %s | %s | %d/3 |'%(name,' | '.join(hms(tm(n)) for n in g),sum(tm(n)<43200 for n in g))]
    a+=['','Each seed controls how the simulator samples familiarity gains. It has no effect on the game itself. Three samples are too few to estimate a success rate.','',
        '## Timing the recommended route','',
        '| Seed | Loops | Exact advance input matches | With advance input | With sequential input | Seconds to spare under 12 hours |','|---:|---:|---:|---:|---:|---:|']
    for n in group:
        m=batch[n][3]
        a+=['| %d | %d | %d | %s | %s | %.1f |'%(m['seed'],m['count'],m['match'],m['estimate'],m['sequential_hms'],43200-tm(n))]
        for ext in ['-pipeline.json','-pipeline.csv','.jsonl']:
            copyfile(OUT/('Ending3-'+n+ext),dst/('seed'+str(m['seed'])+ext))
    a+=['','The model assumes normal speed at 60 fps. While a loop plays, it predicts the next input list using an average familiarity gain of 20. When the loop ends, it uses the sampled gains to recalculate the list and corrects only the differences. Each key takes 20 ms, or 40 ms for consecutive presses of the same key. Shift repeats an action ten times. The total includes any input time left over when the current loop ends.','',
        'Seed %d took %s of gameplay, %.1f s for loop transitions, %.1f s for planning, %.1f s for remaining edits, %.3f s for the tutorial and first inputs, and an estimated %.0f s for the ending.'%(d['seed'],hms(d['elapsed_s']),d['wait_s'],d['check_s'],d['repair'],d['menu'],d['ending']),'',
        'The estimates exclude startup time before selecting New Game, story pop-ups, save and transition delays beyond 0.15 s, recording slowdowns and missed keys. The model reserves 20 s for the ending. It assumes that edits during playback apply to the next loop. We have yet to verify this in a live recording. The slowest seed leaves an average of %.3f s per loop for extra overhead.'%min((43200-tm(n))/batch[n][3]['count'] for n in group),'',
        '## Route selected for seed %d'%d['seed'],'',
        'Loop numbers reflect this simulation. The input log uses "phase" for the internal route type. The stage numbers below match "stage" in timeline.csv. Current familiarity and route feasibility determine which route comes next. Elapsed time includes the tutorial and, in the last row, the ending allowance.','',
        '| Stage | Route | Loops | Duration | Elapsed | Switch condition or goal |','|---:|---|---:|---:|---:|---|']
    elapsed=d['menu'];idx=0;timeline=[]
    for ix,(kind,groupit) in enumerate(itertools.groupby(zip(r,k,p),key=lambda y:y[0]['kind']),1):
        rows=list(groupit);start=idx+1;sec=0
        title,cond=describe(kind,rows[-1][0],d['settings'])
        for row,key,pipe in rows:
            idx+=1;step=float(pipe['total_s'])+(d['ending'] if idx==len(r) else 0)
            elapsed+=step;sec+=step
            timeline.append(dict(loop=idx,stage=ix,stage_name=title,kind=kind,variant=key['variant'],duration_s=round(step,3),cumulative_s=round(elapsed,3),time=hms(elapsed),end=row['end'],body=row['Body'],spirit=row['Spirit'],heart=row['Heart'],hp=row['HP'],mp=row['MP'],actions=len(key['keys'])))
        a+=['| %s | %s | %s | %s | %s | %s |'%(ix,title,str(start) if start==idx else '%s~%s'%(start,idx),hms(sec),hms(elapsed),cond)]
    assert abs(elapsed-tm(best))<1e-5
    with (dst/'timeline.csv').open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(timeline[0]));w.writeheader();w.writerows(timeline)
    a+=['','After the first few rats, the route raises Heart at the altar before hunting the rest. XP from the second group also helps with Scarecrow training. In town, the planner trades zero, one or three bats at a time to shorten potion trades. It also compares routes back through the sewer on the way to the swamp. Time to first reach the Chancellor determines how much crate practice to do near the castle. The total includes eastern practice loops that ran out of mana.','',
        '## Final loop checks','',
        'An independent check replayed each input to verify walls, doors, sewer travel, boss and crystal order, the Time Slug pickup, wine, the Necromancer, the King kill and the final E at the bonfire. Times start at the beginning of the final loop.','',
        '| Event | Elapsed seconds | HP | Mana | Total Chancellor kills |','|---|---:|---:|---:|---:|']
    for t in k[-1]['checkpoints']:a+=['| %s | %.3f | %.1f | %d | %d |'%(t['name'],t['at'],t['hp'],t['mana'],t['fights'])]
    a+=['','## Reproduction and limitations','',
    'From the work directory, run `python -B ending3_under12.py --seed %d` to generate a new offline forecast under the same conditions. Planning time depends on system load. Run `python -B sub_audit.py %s` to check existing results.'%(d['seed'],' '.join(group)),'',
    'The simulator samples familiarity gains uniformly from 14 to 26 and rounds each value before updating the state for the next loop. From the city onward, including the final loop, it plans action costs within each loop using a gain of 14. Skill and door unlocks from conversations are estimates. We have no live trace confirming the random sequence, ticks, combat, unlocks or input handling.','',
    '`policy.json` holds the recommended settings. `timeline.csv` lists the stages for seed %d. The seed-prefixed JSONL files store inputs for each loop, and the corresponding pipeline CSV files break down the timing. Other random sequences require recalculating from the current state.'%d['seed']]
    (dst/'README.md').write_text('\n'.join(a)+'\n',encoding='utf-8')
    print(group,best,d['estimate'],hms(max(map(tm,group))),len(r))
if __name__=='__main__':report(sys.argv[1:])
