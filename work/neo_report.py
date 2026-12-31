"""Offline route comparison for the guard, sewer, and castle changes."""
from sub_audit import read,hms,OUT
import csv,json,sys,shutil
from statistics import median
from eight_report import table
from neo_audit import eastern,western
from ten_check import verify
from ten_stress import stress
def summary(tag):
    print('Checking',tag,flush=True)
    d=verify(tag)
    d.update(west=western(tag),east=eastern(tag),castle=stress(tag))
    print(tag,d['estimate'],[(x['presses'],x['level'],x['passed']) for x in d['east']],d['castle'],sum(r['tests']-r['passed'] for r in d['west']),flush=True)
    return d
def split(logs):
    cuts=[0]+[next(i for i,x in enumerate(logs) if x['kind']==k) for k in ('elder','guards','Mine','Caporal','Town','NecroTalk','Boxes','Finish')]+[len(logs)]
    return [sum(float(r['game_s']) for r in logs[i:j]) for i,j in zip(cuts,cuts[1:])]
def delta(x):
    return ('+' if x>0 else '-' if x<0 else '')+hms(abs(x))
def report(tags):
    dst=OUT/'Ending3-new-route'
    dst.mkdir(exist_ok=True)
    records=[read(t) for t in tags]
    old=[read(t) for t in ('ek0','ek1','ek2')]
    assert len(records)==len(old) and all(y[3]['seed']==b[3]['seed'] and y[3]['settings']==records[0][3]['settings'] for y,b in zip(records,old))
    results=[summary(t) for t in tags]
    dump=lambda name,value:(dst/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    dump('audit.json',results)
    dump('policy.json',records[0][3]['settings'])
    data=[r[3] for r in records]
    times=[x['total_s'] for x in data]
    base=[b[3]['total_s'] for b in old]
    intro=f"""# Stuck in Time Ending 3 route comparison

Across three New Game simulations at normal speed, the new route had a best time of **{hms(min(times))}** and a median of **{hms(median(times))}**. The best run missed eight hours by {hms(min(times)-28800)}. The median improved by {hms(median(base)-median(times))}.

| Seed | Previous route | New route | New minus previous | New route without advance input | Loops |
|---:|---:|---:|---:|---:|---:|"""
    text=[intro]
    for tag,r,b in zip(tags,records,old):
        d=r[3]
        text.append(f"| {d['seed']} | {b[3]['estimate']} | {d['estimate']} | {delta(d['total_s']-b[3]['total_s'])} | {d['sequential_hms']} | {len(r[0])} |")
        for suffix in ['.jsonl','.csv','-pipeline.json','-pipeline.csv']:
            shutil.copyfile(OUT/('Ending3-'+tag+suffix),dst/('seed'+str(d['seed'])+suffix))
        tt=table(tag,r,dst)
        if tag==tags[0]:timeline=tt
    text.append("""
## Fewer sewer visits

1. On the first city visit, defeat the eastern beast and the villager at (80, 33). Sell the hat and tail at the pawnshop for 38 gold.
2. Buy two large mana potions and one health potion for 12 gold each. This leaves 2 gold.
3. Defeat the villagers at (87, 33) and (87, 29). Press R four more times at the second villager's tile. The model still awards 4 gold for talking after the kill.
4. Sell both hats for 30 gold at the pawnshop. Spend all 36 gold on three more large mana potions. Raise Heart at the city altar and inspect the sewer.
5. As sewer familiarity approaches level 10, cut trades based on the XP still needed. Check familiarity after each loop to decide whether to return.

The previous route needed five sewer visits on every seed. Seed 42 also ran out of mana once in the east. The new route needed four visits on each seed. The table shows a replay of the inputs the simulator chose. Potion and conversation counts depend on familiarity at each visit.

| Seed | Loop | Hat sale visits | Villager conversations | Large mana potions | Health potions | Sewer inspections | Level reached | Gameplay time |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|""")
    for r in results:
        for q in r['east']:
            text.append(f"| {r['seed']} | {q['loop']} | {q['sales']} | {q['speeches']} | {q['mana']} | {q['life']} | {q['presses']} | {q['level']} | {hms(q['seconds'])} |")
    text.append("""
## Other changes

- The forest targets are Rodent Affinity 52, Critter Affinity 21 and Hand to Hand 7. The planner considers more ways to raise Heart early at the altar when bringing wine to the guards.
- Near the castle, the route usually sells two villagers' hats for a sword and a mana potion or for two mana potions. Crate movement familiarity and total mana spent determine when to attack the Assassin.
- In the final loop, the planner looks for chances to raise Heart early while farming the Chancellor. It first tries Body 234, Heart 375, Spirit 425 and map research 640. If the run lacks resources or misses an ending requirement, it tries another plan.

## Gameplay time by stage

Each stage sums the `game_s` values. The overall times at the top include inputs and transitions. Even with a shared seed, diverging routes can assign later random draws to different actions. Stage times also reflect familiarity gained in earlier stages.

| Stage | 124 previous | 124 new | 42 previous | 42 new | 731 previous | 731 new |
|---|---:|---:|---:|---:|---:|---:|""")
    cols=[split(x[0]) for b,r in zip(old,records) for x in [b,r]]
    names=['Forest and Fisherman','Elder','Guards','Mine and sewer','City conversations and sewer return practice','Villagers, Samurai and Mana Kill 4','Swamp and ghost','Crates and Assassin','Final loop']
    for i,name in enumerate(names):
        text.append('| '+name+' | '+' | '.join(hms(col[i]) for col in cols)+' |')
    text.append('| Total | '+' | '.join(hms(sum(col)) for col in cols)+' |')
    text.append("""
## Where the route still loses time

On seed 124, the first 490 loops took 3:59:38 including the tutorial and advance input. The run reached the end of the conversation with the Chancellor's ghost at 7:53:10. The crates, Assassin and final loop took another 1:20:32.

We also tested leaving the forest earlier. On seed 124, `na0` targeted Rodent Affinity 40 and Critter Affinity 13. It started guard training about 49 minutes earlier but ran out of mana in the east 13 times before reaching the sewer interaction. Caporal training started about 19 minutes later than before. This comparison excludes input time. Several settings changed together, so the result cannot isolate the effect of rat and critter training.

A separate map check found that the 51 tiles around the Assassin remained cut off when the ghost passage was closed, even with all other doors open. This leaves the eight-hour target an open question.

## Validation and limitations

All seeds used the same archived tutorial log as the previous route to reconstruct a New Game start. We used no save swaps, live game inputs, offline speed boosts or developer commands. The model assumes 60 fps, 57.575 s for the first loop and inputs, 20 s for the ending, 0.15 s per transition, 20 ms per key and 40 ms for consecutive presses of the same key. Shift repeats an action ten times. The planner uses an average familiarity gain of 20 to edit the next loop during playback and adds time for any corrections. Planning time varies with system load.

We replayed each guard and sewer route from its initial loop state. The Chancellor check covered the start of the final loop through the return from the first stat upgrade. Each input list ran with fixed familiarity gains of 14 and 26 and with 100 random sequences. We separately verified the final sequence of doors, bosses, crystals, the King kill and the bonfire interaction.

| Seed | Guard checks passed | Sewer checks passed | Chancellor checks passed | Lowest HP at guard exit | Lowest sewer HP | Lowest Chancellor HP |
|---:|---:|---:|---:|---:|---:|---:|""")
    for r in results:
        def score(key):
            return f"{sum(x['passed'] for x in r[key])}/{sum(x['tests'] for x in r[key])}"
        c=r['castle']
        text.append(f"| {r['seed']} | {score('west')} | {score('east')} | {c['pass_count']}/{c['count']} | {min(q['min_end_hp'] for q in r['west']):.4f} | {min(q['minimum_hp'] for q in r['east']):.4f} | {c['lowest_hp']:.4f} |")
    text.append("""
Pass counts apply only to each tested segment. We did not measure live hit timing, unlocks, conversations with defeated villagers, time available for advance input, missed inputs, menu delays or recording overhead. HP sometimes drops below 1 in combat, so the live success rate remains uncertain.

## Reproduction

In the `work` directory, run `python -B ending3_new.py --seed 124` for a single simulation. Use `python -B ending3_new.py --audit nf0` to check the existing run. The other two runs are `nf1` and `nf2`. The shared settings are in `policy.json` and the combat and trade checks are in `audit.json`. Each seed has a JSONL input log and a timeline CSV. The `estimate` field in its pipeline JSON includes advance input.

## Stages for seed 124

| Stage | Route | Loops | Duration | Elapsed | Switch condition or goal |
|---:|---|---:|---:|---:|---|""")
    (dst/'README.md').write_text('\n'.join(text+timeline)+'\n',encoding='utf-8')
if __name__=='__main__':report(sys.argv[1:] or ['nf0','nf1','nf2'])
