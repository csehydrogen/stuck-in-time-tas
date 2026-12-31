"""Summarize verified 1x new-game projections."""
from sub_audit import *
from sub_report import describe
from ten_check import verify
from ten_stress import stress
from statistics import median
from shutil import copyfile
def condition(k,r,cfg):
    notes={
        'Mine':('Mine entrance',f"Reach interaction level {cfg['earlymine']} at the mine while sewer interaction is below 3"),
        'Town':('Burn hats and train with the Samurai',f"Reach Villager Affinity {cfg['va']}"),
        'Boxes':('Castle crates and bargaining','Kill the Assassin within 5,900 mana spent and check the budget for the next fight'),
        'Assassin':('Assassin','Buy gear and check whether the castle or the final route is within reach'),
        'Chancellor':('Chancellor training','Build enough HP and mana for repeated kills and trips to the altar'),
        'Finish':('Final loop','Reach Necromancer speech 70, defeat four bosses, collect four crystals, get the slug and wine, find love, kill the King and press E at the bonfire'),
        'Altar':('Castle altar','Repeat the trip until the final route is viable'),
        'Fallback':('Castle approach','Recheck the time and resources needed to reach the Assassin'),
        'Potions':('Potions from the Elder','Reach Potion Affinity 2'),
    }
    if k in notes:return notes[k]
    title,cond=describe(k,r,cfg)
    if k=='critters':
        cond='Choose the next hunt based on the rats and tails still needed. Rodent Affinity %s, Critter Affinity %s.'%(r['RodentAffinity'],r['CritterAffinity'])
    if k=='Sewer':title='Explore the sewers'
    return title,cond
def table(name,data,dst):
    logs,keys,pipe,metrics,_=data
    elapsed=metrics['menu'];idx=0;timeline=[];items=[]
    for ix,(kind,grp) in enumerate(itertools.groupby(zip(logs,keys,pipe),key=lambda y:y[0]['kind']),1):
        rows=list(grp);start=idx+1;sec=0
        title,cond=condition(kind,rows[-1][0],metrics['settings'])
        for row,key,p in rows:
            idx+=1
            step=float(p['total_s'])+(metrics['ending'] if idx==len(logs) else 0)
            elapsed+=step;sec+=step
            timeline.append(dict(loop=idx,stage=ix,stage_name=title,kind=kind,variant=key['variant'],duration_s=round(step,3),cumulative_s=round(elapsed,3),time=hms(elapsed),end=row['end'],body=row['Body'],spirit=row['Spirit'],heart=row['Heart'],hp=row['HP'],mp=row['MP'],actions=len(key['keys'])))
        items+=['| %s | %s | %s | %s | %s | %s |'%(ix,title,str(start) if start==idx else '%s-%s'%(start,idx),hms(sec),hms(elapsed),cond)]
    assert abs(elapsed-metrics['total_s'])<1e-5
    with (dst/('seed%d-timeline.csv'%metrics['seed'])).open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(timeline[0]));w.writeheader();w.writerows(timeline)
    return items
def report(names):
    batch=[read(n) for n in names]
    assert len(batch)>=3
    assert all(t[3]['settings']==batch[0][3]['settings'] for t in batch)
    audits=[verify(n) for n in names]
    dst=OUT/'Ending3-8h-attempt'
    dst.mkdir(exist_ok=True)
    theme=batch[0][3]['settings']
    (dst/'policy.json').write_text(json.dumps(theme,indent=2),encoding='utf-8')
    (dst/'audit.json').write_text(json.dumps(audits,indent=2),encoding='utf-8')
    times=[b[3]['total_s'] for b in batch]
    tests=[stress(n,100) for n in names]
    def limited(data,limit):
        p,d=data[2:4]
        return d['total_s']+sum(float(row['sequential'])-float(row['repair']) for prev,row in zip(p,p[1:]) if float(prev['predict_s'])+float(prev['prepare'])>limit)
    limits=[]
    for b,t in zip(batch,tests):
        t['seed']=b[3]['seed']
        t['estimates']={str(cap):hms(limited(b,cap)) for cap in [0,5,10,12,15,20,25,40]}
        assert t['estimates']['0']==b[3]['sequential_hms']
        limits.append('| %d | %s | %s | %s | %s |'%(t['seed'],t['estimates']['0'],t['estimates']['10'],t['estimates']['15'],t['estimates']['20']))
    (dst/'checks.json').write_text(json.dumps(tests,indent=2),encoding='utf-8')
    rows=[];timelines=[]
    for n,b,u in zip(names,batch,audits):
        d=b[3]
        for ext in ['-pipeline.json','-pipeline.csv','.jsonl','.csv']:
            copyfile(OUT/('Ending3-'+n+ext),dst/('seed'+str(d['seed'])+ext))
        timelines.append(table(n,b,dst))
        rows+=['| %s | %d | %s | %s | %s | %s | %s |'%(d['seed'],d['count'],d['estimate'],d['sequential_hms'],('' if d['total_s']<28800 else 'Over ')+hms(abs(28800-d['total_s'])),u['chancellor_familiarity_at_start'],hms(u['final_s']))]
    i=times.index(min(times))
    r,k,p,d,_=batch[i];u=audits[i]
    from eight_compare import overview
    extra=overview(dst,names)
    out=['# Stuck in Time, Ending 3 eight-hour challenge','',
        'The simulator tested the same route rules in %d runs at normal speed. Of those, %d finished in under 8 hours. The fastest took **%s**, the median was **%s** and the slowest took **%s**.'%(len(times),sum(x<28800 for x in times),hms(min(times)),hms(median(times)),hms(max(times))),'',
        'The seed controls only the simulated tile XP rolls. These runs leave the game, its random number generator, the save and the live TAS untouched.','',
        '| Seed | Loops | With advance input | Input between loops | Margin to 8 h | Chancellor familiarity before final loop | Final loop playback |','|---:|---:|---:|---:|---:|---:|---:|']+rows+['']+extra+['',
        '## Where the route saves time','',
        f"1. Aim for Rodent Affinity {theme['rod']}, Critter Affinity {theme['crit']} and Hand to Hand {theme['hand']}. From Rodent Affinity {theme['w8'] if theme['w8']>2 else 35}, prioritize both eastern critter pairs in one trip. Use the second rat pack to combine Scarecrow training with burning loot.",
        f"2. Raise mine entrance familiarity to {theme['earlymine']} before discovering the sewers. Discovery raises the base interaction cost from 88 to 800.",
        f"3. Visit the Priest on trips to the Caporal. Reach Villager Affinity {theme['va']}, Defense Efficiency {theme['defense']} and Mana Kill {theme['mk']}. After burning hats, spend leftover mana on burning tails, talking to the Samurai or training defense. For swamp trips, also test a detour past the third western rat pack and the fire bat to fund gear and potions.",
        "4. Repeat the castle crate route and bargain with the potion merchant. Recheck the cost of reaching the Assassin and the route beyond to see if separate Chancellor training is still necessary.",
        "5. In the final loop, kill the Assassin, the remaining villagers and the Priest. Circle the forest for XP and mana, upgrade gear, then alternate Chancellor kills with trips to the castle altar. If HP runs low, test stepping off the Chancellor tile and back to reset the attack timer.",'',
        '## When the route changes','',
        'At Rodent Affinity 18, train Hand to Hand to 5 at the Scarecrow. At 26, train to 7. Then compare rat and tail counts from both packs with the time to burn the loot. At 35, first check whether one loop can cover both eastern critter pairs and burn 20 rats and four tails. Reach speech 11 with the Fisherman and 20 with the Elder for Potion Affinity 2. After reaching guard speech 20, return with wine.','',
        'In town, check Caporal speech 10, Blacksmith 10, Caporal 21 and 31, Priest 7 and sewer interaction 20. Most runs reach Priest 7 on a Caporal trip. After burning hats, add Samurai conversations up to speech 12 if each costs less than 2.4 extra seconds after the first conversation bonus. Then compare training at 3.6 seconds per gold spent. Reach Villager Affinity 12 and Defense Efficiency 7, followed by Blacksmith speech 15 and Caporal 41.','',
        "At Necromancer speech 10, use Ghost Vision to talk to the Chancellor's ghost. At crate passage familiarity 11 or higher, recheck the Assassin deadline and stat gains after the Chancellor fight. If feasible, train on the Chancellor and reach Ending 3 in the same loop.",'',
        '## Timing assumptions and limits','',
        'The model starts from a synthetic tutorial state and sets unknown travel XP to zero. It assumes 60 fps, with no offline speed boost, save swaps or developer commands.','',
        'For seed %s, the estimate includes %s of gameplay, %.1f s for loop transitions, %.1f s for route planning, %.1f s for remaining input, %.3f s for the tutorial and initial input, and %.0f s for the ending. It includes training loops that ran out of mana.'%(d['seed'],hms(d['elapsed_s']),d['wait_s'],d['check_s'],d['repair'],d['menu'],d['ending']),'',
        'During playback, the model assumes a gain of 20 XP to plan and enter the next loop. At the end it recalculates using rounded uniform rolls from 14 to 26 and adds the cost of correcting any wrong inputs. It allows 20 ms for distinct keys and 40 ms for consecutive presses of the same key. Shift repeats an action ten times.','',
        'Allow extra time for the menu before New Game, pop-ups, missed keys, transitions longer than 0.15 seconds and recording overhead. The 20-second ending allowance is an estimate. From town onward, the model uses 14 XP per action to estimate costs within a loop. Check unlock timing, combat ticks, advance input and the long final loop in the game. A few seeds cannot establish a live success rate.','',
        '## Less time for advance input','',
        'When playback starts, the game copies actions and repeat counts into a separate list. This simulation assumes the editable list stays available. The input windows and typing rates below are model assumptions.','',
        'If prediction and typing together exceed the time limit for a loop, the model moves all edits to the end of that loop. The table uses the original prediction and input logs.','',
        '| Seed | No advance input | Up to 10 s | Up to 15 s | Up to 20 s |','|---|---:|---:|---:|---:|']+limits+['',
        '## Stages for seed %d'%d['seed'],'',
        'Loop numbers apply to this seed. Stats and tile familiarity determine the next route. `stage` in the timeline gives the order, while `phase` in the input log identifies the route type. Elapsed time includes the tutorial.','',
        '| Stage | Route | Loops | Duration | Elapsed | Switch condition or goal |','|---:|---|---:|---:|---:|---|']+timelines[i]+['',
        '## Final loop checks','',
        'On seed %d, the final loop spent %.1f mana through the Assassin kill. The first Chancellor fight began with Body %d, Spirit %d and Heart %d. The route upgraded the weapon %d times and bought %d large mana potions and %d health potions.'%(d['seed'],u['first_assassin_mana_spent'],*u['first_chancellor_stats'],u['forge'],u['mana_buys'],u['life_buys']),'',
        'The Assassin must die within 5,900 mana spent. The simulation replayed the inputs for castle entry and the first Chancellor fights. The full route check covers walls and gates, boss and crystal order, Chancellor kills and pressing E at the bonfire after killing the King. Times start at final loop playback.','',
        '| Event | Elapsed (s) | HP | Mana | Chancellor kills so far |','|---|---:|---:|---:|---:|']
    for t in k[-1]['checkpoints']:out+=['| %s | %.3f | %.1f | %d | %d |'%(t['name'],t['at'],t['hp'],t['mana'],t['fights'])]
    out+=['','## Risk during Chancellor training','',
        'The test replayed the same inputs from the start of the final loop through the first round of Chancellor training and the return from the altar. Each seed used fixed XP gains of 14 and 26 plus 100 randomized trials. Of %d segment trials, %d passed. The lowest projected HP was %.4f. A small change in hit timing could still end a live run. These trials cover only that segment.'%(sum(t['count'] for t in tests),sum(t['pass_count'] for t in tests),min(t['lowest_hp'] for t in tests)),'',
        '## Reproduce the results','',
        'In `work`, run `python -B ending3_eight.py --seed %d` for an offline projection with the same settings. Check existing results with `python -B ten_check.py %s`. CPU load affects computation time.'%(d['seed'],' '.join(names)),'',
        '`policy.json` contains the settings, `audit.json` summarizes route checks and `checks.json` covers advance input and XP variation. Each seed has a JSONL input log. The timeline CSV tracks elapsed time, the pipeline CSV tracks advance input and corrections, and the base CSV lists skills and state per loop. The pipeline JSON gives the final estimate.']
    (dst/'README.md').write_text('\n'.join(out)+'\n',encoding='utf-8')
    print(names,times)
if __name__=='__main__':report(sys.argv[1:])
