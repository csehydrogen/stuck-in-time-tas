"""Validate the offline comparison and extract elapsed time by milestone."""
import json,csv,statistics,collections
from fast_report import read,save_csv,PHASE
from rapid_sim import OUT,hms
from pathlib import Path
PHASE['ReturnFarm']=27
def totals(group):
    return sum(float(z[k]) for z in group for k in ('game_s','keys_s','compute_s','wait_s'))
def stats(n):
    x,rr,routes=read(n)
    s=next(r for r in rr if int(r['ManaKill'])>=1)
    a=[r for r in rr if r['kind']=='ReturnFarm']
    b=a[-1] if a else s
    assert int(b['RodentAffinity'])>=56 and int(b['CritterAffinity'])>=21
    assert all(int(r['ManaKill'])>=1 and r['end']=='ok' for r in a)
    assert all(float(z['MP'])>0 and float(z['HP'])>0 for z in rr if z['kind']=='Finish')
    prev=rr[int(a[0]['loop'])-2] if a else s
    assert routes[-1]['checkpoints'][-1]['name']=='Ending 3'
    return {'Run':n,'Seed':x['seed'],'Rodent':s['RodentAffinity'],'Critter':s['CritterAffinity'],
            'Password':next(r['elapsed'] for r in reversed(rr) if r['kind']=='guards'),
            'ManaKill 1':s['elapsed'],'ManaKill on return':a[0]['ManaKill'] if a else 'N/A',
            'Return start':prev['elapsed'] if a else 'N/A','Return loops':len(a),
            'Return training time':hms(totals(a)),'Return end':b['elapsed'] if a else 'N/A',
            'Total loops':len(rr),'Finish':x['estimated'],'Seconds':round(x['total_seconds']),
            'Minimum HP':min(float(z['HP']) for z in rr if z['end']=='ok'),
            'Phase at 12 hours':next(z['kind'] for z in rr if float(z['elapsed_s'])>=43200)}
def diff(x):return ('+' if x>0 else '-' if x<0 else '')+hms(abs(x))
def main():
    names=['mback23m1','mback40m1','mback40m3','mback46m1','mback49m1','mback52m1','mback54m1','mback56m1',
           'mk46s42','mk56s42','mk46s731','mk56s731','order124','order42','order731']
    runs={n:stats(n) for n in names}
    save_csv('Ending3-ManaKill-comparison.csv',list(runs.values()))
    base=runs['mback56m1']['Seconds']
    doc=['# Return to the forest after learning ManaKill','',
         'These simulations compare times to Ending 3 at normal speed. Every route targets RodentAffinity 56 and CritterAffinity 21. The table shows both levels when ManaKill 1 unlocks. Training on the way to the Guard can also increase affinity.','',
         '## When to return on the same seed','',
         'Seed 124 uses a baseline that finishes forest training first. The baseline also restores mana at the fireflies after trading bats with the Elder. Every difference is relative to that baseline.','',
         '| Rodent / Critter | Password | ManaKill 1 | ManaKill on return | Training after return | Finish | Difference |',
         '|---|---:|---:|---:|---:|---:|---:|']
    for n in names[:8]:
        r=runs[n]
        doc.append('| {Rodent} / {Critter} | {Password} | {ManaKill 1} | {ManaKill on return} | {Return training time} | {Finish} | '.format(**r)+diff(r['Seconds']-base)+' |')
    doc+=['','## Results across seeds','',
          '| Seed | Previous route | Leave at Rodent 46 | Finish forest first | Time difference for returning |',
          '|---|---:|---:|---:|---:|']
    for i in (124,42,731):
        a,b=[runs[f'mback{k}m1' if i==124 else f'mk{k}s{i}'] for k in (46,56)]
        doc.append(f"| {i} | {runs['order'+str(i)]['Finish']} | {a['Finish']} | {b['Finish']} | {diff(a['Seconds']-b['Seconds'])} |")
    ctrl=json.loads((OUT/'Ending3-mk-control.json').read_text())
    doc+=['','## Isolating mana recovery','',
          'Starting from the same simulated state after loop 484 at Rodent 40 and Critter 14, only the ManaKill level changed. The base familiarity gain was fixed at 20. This comparison counts gameplay time alone. Full runs also include inputs and waits.','',
          '| ManaKill | Training loops | Forest training time |','|---:|---:|---:|']
    for x in ctrl:doc.append('| {mana} | {loops} | {game} |'.format(**x))
    doc+=['','## Route rules','',
          '* Each kill restores mana equal to XP earned times ManaKill level divided by 50. Burning rats or tails at the bonfire restores none.',
          '* Once Rodent Cape unlocks, collecting 20 rats creates a cape. The planner compared stopping at 19 with burning some rats along the way.',
          '* The planner checks movement, password, sewer and Corporal dialogue requirements. It verifies the sequence through defeating the King and using the slug at the bonfire.',
          '',f"These estimates start from post-tutorial observations and use offline simulation. The lowest remaining HP across trials was {min(r['Minimum HP'] for r in runs.values()):.3f}. Damage, input lag and retries can affect actual times. Estimates include 57.575 seconds of setup, 20 ms between inputs, 0.75 seconds per transition, planning time and 20 seconds for the ending. The trials establish neither a minimum familiarity requirement nor the fastest possible route.",
          '', '## Files', '', '* [Comparison](Ending3-ManaKill-comparison.csv)','* [Leave for the city at Rodent 46](Ending3-mback46m1.csv)','* [Finish forest training first](Ending3-mback56m1.csv)','* [Simulator](../work/mk_route.py)','', 'Run these commands from the work folder to reproduce the settings.','',
          '~~~powershell','python -B mk_route.py --label retest46 --seed 124 --rush 46 --mk 1 --guard 1 --model 1','python -B mk_route.py --label retest56 --seed 124 --rush 56 --mk 1 --guard 1 --model 1','~~~']
    (OUT/'Ending3-ManaKill.md').write_text('\n'.join(doc)+'\n',encoding='utf8')
    print('\n'.join(doc[8:25]))
if __name__=='__main__':main()
