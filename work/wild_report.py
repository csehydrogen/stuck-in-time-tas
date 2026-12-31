"""Audit summaries for the offline forest action trials."""
import json, csv, shutil
from pathlib import Path
from sub_audit import read,OUT,hms
from statistics import median
from eight_report import table
dst=OUT/'Ending3-forest'
tags=['wg0','wg1','wg2']
def compare(name):
    with (OUT/('Ending3-'+name+'.csv')).open(encoding='utf-8-sig') as fi:rows=list(csv.DictReader(fi))
    rec=json.loads((OUT/('Ending3-'+name+'.json')).read_text(encoding='utf-8'))
    assert rec['seed']==124 and rec['complete'] and not rec['resume']
    def before(kind):
        i=next((i for i,r in enumerate(rows) if r['kind']==kind),len(rows))
        return sum(float(r['game_s']) for r in rows[:i])
    level=next(r for r in rows if r['kind']=='guards')
    return {'run':name,'rat':level['RodentAffinity'],'critter':level['CritterAffinity'],'guard_s':before('guards'),'first_mine_s':before('Mine'),'caporal_s':before('Caporal'),'end_s':before('End'),'east_warmups':sum(r['kind']=='East' for r in rows)}
def write():
    pairs=[(read('nf'+str(i)),read(t)) for i,t in enumerate(tags)]
    audits=[json.loads((dst/(t+'-audit.json')).read_text()) for t in tags]
    assert all(a[3]['settings']==pairs[0][1][3]['settings'] and a[3]['seed']==b[3]['seed'] for b,a in pairs)
    snapshots=[compare(n) for n in ('wl2','wl1','wl3','wg0')]
    with (dst/'low-affinity.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.DictWriter(out,fieldnames=snapshots[0]);w.writeheader();w.writerows(snapshots)
    (dst/'policy.json').write_text(json.dumps(pairs[0][1][3]['settings'],indent=2))
    body=[];forest=[]
    for i,(b,a) in enumerate(pairs):
        m=a[3];t=tags[i];stats=audits[i]
        assert m['seed']==stats['seed']
        for suffix in ['.jsonl','.csv','-pipeline.csv','-pipeline.json']:
            shutil.copyfile(OUT/('Ending3-'+t+suffix),dst/('seed'+str(m['seed'])+suffix))
        table(t,a,dst)
        q=stats['forest'];o=stats['prior']
        body.append(f"| {m['seed']} | {b[3]['estimate']} | {m['estimate']} | {hms(b[3]['total_s']-m['total_s'])} | {m['sequential_hms']} |")
        forest.append(f"| {m['seed']} | {o['loops']} | {q['loops']} | {hms(o['wall'])} | {hms(q['wall'])} | {hms(o['wall']-q['wall'])} | {q['rats']:,} | {q['critters']} |")
    low=['| '+r['rat']+' / '+r['critter']+' | '+' | '.join(hms(r[k]) for k in ('guard_s','first_mine_s','caporal_s','end_s'))+' | '+str(r['east_warmups'])+' |' for r in snapshots]
    text="""# Stuck in Time forest training experiments

We found no way to duplicate Rodent or Critter Affinity gains or get extra rewards from depleted nests. Burning rats and tails on the way to the Elder shortened the forest by 11 to 15 loops. The fastest of three complete simulations took 9:12:11.

## Repeated firefly XP

On a tile with three fireflies left, press E, E, T, then repeat E. With two fireflies, start with E, T. Using T on the last firefly leaves the XP reward for E available. At Firefly Friend 0, each extra E grants 75 character XP for the current loop. It costs mana and grants no extra mana or permanent affinity. The simulation also reproduced this without Eat Them.

1. We tested 768 combinations covering one to three fireflies, both states of Eat Them and all 128 seven-key sequences of E and T. Neither mana nor Spirit Control increased after depletion.
2. We checked 1,645 possible insertion points in the previous route's 476 forest loops on seed 124. Only 47 had enough points and mana to raise Heart earlier. The improvements in loops 262 to 264 saved just 0.35 s in total.
3. In those three loops, pressing E twice on the two remaining fireflies earned the same XP and saved a total of 1.30 s. These isolated tests exclude input time and later familiarity changes. The full route omits the firefly XP trick.

## Burning items on the way to the Elder

The route targets Rodent Affinity 52 and Critter Affinity 21. Each rat gives 55 affinity XP and each tail gives 75. Reaching those levels after the tutorial requires burning at least 7,372 rats and 741 tails. The ending itself has no such level requirements.

1. Consider combining the routes at Rodent Affinity 48 or higher, Hand to Hand 7 and Potion Affinity below 2, with about 250 rats and at most 60 tails left to burn. Visit the Fisherman first if you lack Eat Them.
2. Burn ten rats from the first nest. Hunt ten more at the eastern nest and two pairs of critters, then press E eleven times at the bonfire.
3. Tails burn first, so the fire consumes four tails and seven rats. Discard the three remaining rats and recharge once more at the northern fireflies.
4. Hunt three bats in the mine and trade them to the Elder for three potions. Spend the remaining mana on conversation. Recheck affinity and conversation familiarity at the start of the next loop. Each seed used this combined route 15 times.

Times include the tutorial and advance input up to the start of guard training. Counts show how many items the new route burned after the tutorial.

| Seed | Previous loops | New loops | Previous time | New time | Time saved | Rats | Tails |
|---:|---:|---:|---:|---:|---:|---:|---:|
"""+'\n'.join(forest)+"""

## Leaving the forest with lower affinity

The table shows the actual levels at the start of guard training on seed 124. At lower affinity, the planner also considered two western critters, different weapon pickup orders, killing the Elder and replenishing potions. Even with targets of 42/15, Rodent Affinity reached 43 while gathering tails. Times show cumulative gameplay only, excluding input and transitions. Each route ran independently from New Game to the ending.

| Rodent / Critter Affinity | Guard training | Mine training | Caporal training | Ending 3 | Eastern practice loops before the sewer |
|---|---:|---:|---:|---:|---:|
"""+'\n'.join(low)+"""

At 43/15, guard training started earlier, but mana shortages forced return trips in the east and fights in the city took longer. The 46/17 route reached the city in a similar time but finished later. Other routes and seeds could still save time.

## New Game to Ending 3

| Seed | Previous route | New route | Time saved | New route without advance input |
|---:|---:|---:|---:|---:|
"""+'\n'.join(body)+"""

We reconstructed the initial state in the simulator from an archived tutorial log. We did not launch the game or change game files, the current save or the live TAS. The model uses normal speed at 60 fps, 0.15 s per loop transition, 20 ms per key and 40 ms for consecutive presses of the same key. Shift repeats an action ten times. The tutorial and initial inputs take 57.575 s, with another 20 s reserved for the ending. The planner uses an average familiarity gain of 20 to enter the next list during playback. At the end of each loop, it corrects the list using the sampled gains.

For each seed, we replayed every input up to the first guard training loop to check burn counts, timing, HP and mana. We retested the guards, sewer and first Chancellor training segment with fixed tile XP gains of 14 and 26 and with 100 random sequences. We also checked the order of doors, bosses, crystals, the King kill and the return to the bonfire. The simulator applies skill gains at loop end, so XP from the second nest just after burning rats may differ slightly in the game. HP sometimes falls below 1. We did not measure live hit timing, unlocks, advance input, screen transitions or recording overhead.

## Reproduction

Run these commands from the `work` directory.

- Test reward combinations with `python -B wild_xp.py` and earlier Heart upgrades with `python -B wild_check.py`.
- Run the new route with `python -B ending3_forest.py --seed 124`. Check an archived run with `python -B ending3_forest.py --audit wg0`. Runs `wg1` and `wg2` correspond to seeds 42 and 731.
- Try a lower affinity target with `python -B wild_run.py trial4315 124 --rod 42 --crit 15 --begin4 32 --recover 1 --serial`. The `low-affinity.csv` file records cumulative `game_s` values.
- Shared settings are in `policy.json`. Each seed has a timeline CSV, a JSONL input log and a pipeline JSON with the final time. The `wg*-audit.json` files contain the check results.
"""
    (dst/'README.md').write_text(text,encoding='utf-8')
if __name__=='__main__':write()
