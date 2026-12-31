"""Read checked offline routes and export their loop programs, conditions, and timing."""
from fast_report import read,fmt,save_csv,P
from rapid_sim import hms,PROFILE,OUT
from rapid_trace import trace
import json,itertools,statistics
P=P.copy()
P[2]=('Scarecrow training','Go straight to the Scarecrow and use it up to 10 times',f"HandToHand ≥ {PROFILE['hand']}")
P[3]=('Critter and rat training','Hunt rats and critters and burn them together. Compare firefly stops from RodentAffinity 35',f"Try the western route at RodentAffinity ≥ {PROFILE['rodent']} and CritterAffinity ≥ {PROFILE['critter']}")
P[14]=('Villager training','Return with hats and burn them. Defeat the Priest too if time permits',f"VillagerAffinity ≥ {PROFILE['villager']}. Train elsewhere first if no route brings back two or more hats")
P[20]=('Shop and crate passage','Talk to the shopkeeper for a discount. Practice buying weapons and making round trips through the crates','Go to 23 if the first Assassin kill meets the deadline. Otherwise go to 22 if movement familiarity at (92,31) ≥ 26 or a round trip is impossible')
P[22]=('Assassin training','Kill the Assassin in time, then repeat for 10 gold per extra kill if possible','One Chancellor kill in the castle is possible, or Assassin T ≥ 8 and the castle approach is available for practice')
P[23]=('Castle Chancellor','Buy a shield and potions and repeat Chancellor kills. Spend up to four points on Body if Chancellor T is 16 to 22, Heart ≥ 3, at least 750 mana is available and the altar is reachable','Test the finish if Chancellor T ≥ 16, consecutive kills ≥ 5 and shield ≥ 7 project Body ≥ 120 and Heart ≥ 60. Also test at eight consecutive kills on the preferred route or five with Chancellor T ≥ 26. Go straight to 26 if the forecast succeeds')
P[24]=('Extra altar training','If the finish fails, practice available actions between the Chancellor and the altar','Go to 26 when the next forecast succeeds. Return to 24 if the route weakens. This phase is optional')
def report(names):
    runs=[read(n) for n in names]
    s,rs,keys=runs[0]
    print('Verified',[(ss['seed'],ss['loops'],ss['estimated']) for ss,_,_ in runs])
    phases=[];programs={};segments=[]
    for i,(name,action,cond) in enumerate(P,1):
        rows=[r for r in rs if r['phase']==i]
        sec=sum(sum(float(r[k]) for k in ['game_s','keys_s','compute_s','wait_s']) for r in rows)
        phases.append({'Phase':i,'Loop':name,'Actions':action,'Advance when':cond,'Runs':len(rows),'Duration':hms(sec),'Cumulative':rows[-1]['elapsed'] if rows else 'Skipped','Heart':fmt(rows,'Heart') if rows else '','Distinct sequences':len(set(r['variant'] for r in rows))})
    for vid,items in itertools.groupby(zip(rs,keys),lambda pair:pair[0]['variant']):
        g=list(items); r,k=g[0];last=g[-1][0];i=r['phase'];name,action,cond=P[i-1]
        pid=programs.setdefault(k['keys'],len(programs)+1)
        idx=int(last['loop'])
        endstate='  '.join(f'{tag}={last[tag]}' for tag in ['RodentAffinity','HandToHand','CritterAffinity','Guard','ElderSpeech','Sewer','Smith','Caporal','PriestSpeech','VillagerAffinity','SamuraiSpeech','DefenseEfficiency','Necro','Boxes','AssassinLv','ChancellorLv'])
        segments.append({'Program':pid,'Phase':i,'Variant':vid,'Loop':name,'First loop':r['loop'],'Last loop':idx,'Consecutive runs':len(g),'Cumulative time':last['elapsed'],'Advance when':cond,'Next variant':rs[idx]['variant'] if idx<len(rs) else 'Ending','Final model state':endstate if i!=26 else 'Bonfire reached','In-game sequence':k['keys']})
    save_csv('Ending3-rapid-phase-table.csv',phases)
    save_csv('Ending3-rapid-programs.csv',segments)
    print('programs',len(programs),'segments',len(segments))
    return runs,phases,len(programs)
def duration(rows,lo,hi):
    return sum(float(r[k]) for r in rows if lo<=r['phase']<=hi for k in ('keys_s','game_s','compute_s','wait_s'))

def write(prefix='opt'):
    names=[prefix+str(n) for n in (124,42,731)]
    runs,phases,count=report(names)
    ref=[read('final'+str(n)) for n in (124,42,731)]
    med=statistics.median(s['total_seconds'] for s,_,_ in runs)
    out=['# Stuck in Time | Optimizing Ending 3','',f'The median estimate across three seeds at normal speed was **{hms(med)}**. Reaching 12 hours requires another **{hms(med-43200)}** in savings. Timing starts at the main menu, covers defeating the King and burning the Time Slug at the bonfire, and includes 20 seconds for the ending.','',
         '## Full simulations','',
         '| Seed | Previous | Revised | Time saved | Loops | Final loop | Final Heart |',
         '|---|---:|---:|---:|---:|---:|---:|']
    traces=[]
    for n,(s,rs,ks),(b,_,_) in zip(names,runs,ref):
        q=trace(n)
        traces.append(q)
        (OUT/('Ending3-'+n+'-trace.json')).write_text(json.dumps(q,indent=2),encoding='utf8')
        assert q['counts']['nec_steps']==ks[-1]['talks']
        out.append(f"| {s['seed']} | {b['estimated']} | {s['estimated']} | {hms(round(b['total_seconds'])-round(s['total_seconds']))} | {s['loops']} | {hms(duration(rs,26,26))} | {rs[-1]['Heart']} |")
        print(n,'lowest successful HP',min(float(r['HP']) for r in rs if r['end']=='ok'),'at 12h',next((r['kind'] for r in rs if float(r['elapsed_s'])>=43200),None),'finish',rs[-1]['HP'],rs[-1]['MP'],q['Heart'],q['counts'])
    s,rs,ks=runs[0]
    q=traces[0]
    v=ref[0][1]
    out+=['','## Where the time went','', 'Seed 124 phase totals include input, planning and waits. Only the overall total includes setup and the ending screen.','',
          '| Phase | Section | Previous | Revised | Change |','|---|---|---:|---:|---:|']
    for a,b,n in [(1,4,'Rats, Fisherman, Scarecrow and critters'),(5,6,'Western beasts and Guard'),(7,14,'Sewer and city entry'),(15,20,'Town, Samurai, Hydras and Chancellor’s ghost'),(21,23,'Shop, crates and Assassin'),(24,25,'Chancellor and altar training'),(26,26,'Final loop')]:
        t0=duration(v,a,b); t1=duration(rs,a,b)
        out.append(f"| {str(a)+' to '+str(b) if a!=b else a} | {n} | {hms(t0)} | {hms(t1)} | {hms(abs(round(t0)-round(t1)))} {'saved' if t0>=t1 else 'longer'} |")
    out+=['','## Why high Heart still takes time','',
          'Heart increases the mana spent per tick in the simulator. Heart 235 spends 71.5 per tick and Heart 380 spends 115. Every action takes at least one tick. More Heart cannot speed up a one-tick action or reduce key input time.','',
          '| Seed 124 | Previous | Revised |','|---|---:|---:|']
    old=trace('final124')
    def table(t,r):
        last=r[-1]
        c=t['counts']
        return [
            ('Heart on reaching the Chancellor',t['arrivalHeart']),
            ('GO to the Chancellor',hms(t['stage'][0]['at'])),
            ('GO to Heart 235',hms(t['Heart'][235]) if 235 in t['Heart'] else 'Not reached'),
            ('GO to target Heart',hms(t['Heart'][int(last['Heart'])])),
            ('Chancellor kills',t['nch']),
            ('Necromancer training conversations',c['nec_steps']),
            ('Time spent talking',hms(c['nec_ticks']/60)),
            ('One-tick training conversations',c.get('nec_one',0)),
            ('In-game actions',t['steps']),
            ('Minimum execution time at 60 ticks per second',hms(t['steps']/60)),
            ('Estimated execution time',hms(t['at'])),
            ('Input time',hms(float(last['keys_s']))),
            ('Total including input and waits',hms(duration(r,26,26)))]
    for (n,a),(_,b) in zip(table(old,v),table(q,rs)):out.append(f'| {n} | {a} | {b} |')
    st={v['name']:v['at'] for v in q['stage']}
    out+=['',f"At 12 hours all three seeds were in phase 19 training Necromancer speech. Phases 1 to 4 alone took {hms(duration(rs,1,4))} on seed 124. In the final loop, map research, crystal collection, the King and the bonfire took {hms(st['Ending 3']-st['Speech trained'])} after speech training.",'','## Route changes','',
          '* Buy Heart early. Reduce firefly stops from RodentAffinity 35. At level 56 the first ten rats yield 11 points.',
          '* Some town routes defeat the Priest early to raise BodyControl. Practice the shop discount conversation and the Assassin approach together.',
          '* Choose training routes by Chancellor familiarity per hour, including the first-hit bonus. Test altar trips and stat growth separately for routes that support consecutive kills.',
          '* In the final loop, first aim for Body 30, Spirit 8 and Heart 12 at the altar. If mana is tight early on, try Body 33, Spirit 10 and Heart 5 instead. Next test Heart 380 and compare other allocations if resources fall short.','',
          '## The 26 phases and their transition conditions','',
          'The table totals time spent in each phase for seed 124. Phase numbers stay fixed even when the route skips or revisits a phase. R talks, E interacts and T fights. At the altar these keys raise Heart, Spirit and Body respectively.','',
          '| Phase | Loop | Runs | Duration | Advance when |','|---|---|---:|---:|---|']
    for phase in phases:
        out.append('| {Phase} | {Loop} | {Runs} | {Duration} | {Advance when} |'.format(**phase))
    out+=['','## Verification','',
        f'Seed 124 used {count} distinct key sequences. The simulator replayed every edit in memory for all three seeds and checked it against the target sequence. It also recomputed the final sequence and checkpoints, verifying the King’s defeat, love, the final E at the bonfire and positive HP and mana.',
        '', 'The simulator used tutorial observations and set unrecorded movement familiarity to zero. It samples gains from 14 to 26 and assumes 14 when checking whether a loop can finish. Story unlocks, combat and healing may differ in the live game.',
        '', 'Estimates include 20 ms between inputs, 0.75 seconds per loop transition, 57.575 seconds of setup, 20 seconds for the ending and measured planning time. Live save delays, frame drops, retries and recording overhead remain unverified. Seeds control the simulator RNG.',
        '', f"Western beast training left as little as {min(float(r['HP']) for _,rows,_ in runs for r in rows if r['kind']=='elder' and r['end']=='ok'):.3f} HP. Small damage differences could require a new route. Training in the east and the swamp includes moving until mana runs out to raise familiarity for the next loop.",
        '', '## Files','',
        '* [Phase transitions](Ending3-rapid-phase-table.csv)',
        '* [Consecutive runs and key sequences for seed 124](Ending3-rapid-programs.csv)',
        f'* [Loop timing and state](Ending3-{prefix}124.csv)',
        f'* [Full key sequences and checkpoints](Ending3-{prefix}124.jsonl)',
        f'* [Final loop analysis](Ending3-{prefix}124-trace.json)',
        '* [Offline simulator](../work/rapid_sim.py)',
        '', 'From the work folder, run `python -B rapid_sim.py --plan --seed 124 --label check124`. Repeat for seeds 42 and 731. Planning time varies with system load.']
    (OUT/'Ending3-optimization.md').write_text('\n'.join(out)+'\n',encoding='utf8')
if __name__=='__main__':write()
