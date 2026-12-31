"""Stage comparisons across complete zero-bonus offline routes. Does not add input estimates to bare simulations."""
from sub_audit import *
GROUPS=[
    ('Forest training',{'rats','critters','scarecrow','fisher'}),
    ('Elder and guards',{'elder','guards','Potions'}),
    ('Mine and first town visit',{'Mine','East','Sewer'}),
    ('Town and Samurai training',{'Caporal','Forge','Mana3','Return sewer','Town','Samurai','SamuraiTalk','Priest'}),
    ('Swamp and ghost',{'Swamp','NecroTalk','Ghost'}),
    ('Crates and Assassin',{'Boxes','Assassin','Chancellor','Altar','Fallback'}),
    ('Final loop',{'Finish'})]
def duration(s):
    sec=round(s)
    h,rest=divmod(sec,3600)
    m,sec=divmod(rest,60)
    return (f'{h}h ' if h else '')+(f'{m}m ' if m else '')+f'{sec}s'
def section(label):
    prefix=OUT/('Ending3-'+label)
    j=json.loads(prefix.with_suffix('.json').read_text(encoding='utf-8'))
    if j['resume'] or not j['complete']:return None
    with prefix.with_suffix('.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    if not rows or rows[-1]['kind']!='Finish':return None
    assert set(x['kind'] for x in rows)<=set().union(*(k for _,k in GROUPS))
    sec=[sum(float(x['game_s']) for x in rows if x['kind'] in kinds) for _,kinds in GROUPS]
    if not all(sec):return None
    return sec
def overview(dst,names):
    choices='tg0 tg1 tg2 eb0 eb1 eb2 eb3 ec2 ec3 ed0 ed1 ed2 ed3 ee0 ee1 ee2 ee3 ef0 ef1 ef2 eg0 eg1 eg2 eg3 ei0 ei1 ei2 ei3 ej0 ej1 ej2 ej3 ek0 ek1 ek2'.split()
    scores={}
    for n in dict.fromkeys(choices+names):
        if (OUT/('Ending3-'+n+'.json')).exists():
            values=section(n)
            if values:scores[n]=values
    group=[read(n)[3] for n in names]
    best=min(group,key=lambda j:j['total_s'])
    bestname=names[group.index(best)]
    ten={124:'tg0',42:'tg1',731:'tg2'}
    base=ten[best['seed']]
    lo={n:min(scores,key=lambda s:scores[s][i])for i,(n,kinds) in enumerate(GROUPS)}
    bound=sum(min(values)for values in zip(*scores.values()))
    with (dst/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        fields=['RodentAffinity','CritterAffinity','HandToHand','PotionAffinity','SpiritControl']
        final=['VillagerAffinity','DefenseEfficiency','ManaKill']
        w.writerow(['label','seed']+['Mine entry '+k for k in fields]+['Ending '+k for k in final]+[i for i,_ in GROUPS]+['Gameplay (s)','Total with advance input (s)'])
        for n,values in scores.items():
            j=json.loads((OUT/('Ending3-'+n+'.json')).read_text())
            full=OUT/('Ending3-'+n+'-pipeline.json')
            sec=round(json.loads(full.read_text())['total_s'],3) if full.exists() else ''
            with (OUT/('Ending3-'+n+'.csv')).open(encoding='utf-8-sig') as src:
                complete=list(csv.DictReader(src))
            a=next(row for row in complete if row['kind']=='Mine')
            w.writerow([n,j['seed']]+[a[k] for k in fields]+[complete[-1][k] for k in final]+[round(s,3) for s in values]+[round(sum(values),3),sec])
    route=read(bestname)[2]
    before_boxes=best['menu']+sum(float(p['total_s']) for p in itertools.takewhile(lambda y:y['kind']!='Boxes',route))
    before_finish=best['menu']+sum(float(p['total_s']) for p in route[:-1])
    baseline=read(base)[3]
    delta=baseline['total_s']-best['total_s']
    rows=['## Gap to eight hours','',
        'On seed %d, the previous route took %s. The new route saved %s. It reached the castle crates in %s and the start of the final loop in %s.'%(best['seed'],duration(baseline['total_s']),duration(delta),duration(before_boxes),duration(before_finish)),'',
        'The fastest run finished %s %s the target. Gameplay alone took %s, excluding transitions and typing.'%(duration(abs(best['total_s']-28800)),'over' if best['total_s']>=28800 else 'under',duration(sum(scores[bestname]))),'',
        'The table compares `game_s` in the two route logs for seed %d. The last column gives the fastest time for each stage across %d completed runs. The advance input estimate uses conservative loop times, which add %.1f seconds to the gameplay total on this seed.'%(best['seed'],len(scores),best['elapsed_s']-sum(scores[bestname])),'',
        '| Stage | Previous | Current | Best for stage |','|---|---:|---:|---:|']
    for i,(name,_) in enumerate(GROUPS):
        rows.append('| %s | %s | %s | %s |'%(name,hms(scores[base][i]),hms(scores[bestname][i]),hms(scores[lo[name]][i])))
    rows+=['| Total | %s | %s | %s |'%(hms(sum(scores[base])),hms(sum(scores[bestname])),hms(bound)),'',
        'The stage bests show where to look for time savings. Each stage starts with different stats and tile familiarity, so the times may be impossible to combine in a single run. Untested routes could also be faster. See `comparison.csv` for the times in seconds.']
    rows+=['','## Route order and training targets','',
        'On seed 124, both runs left the forest with Rodent Affinity 52, Critter Affinity 21 and Hand to Hand 7. Lowering the Potion Affinity target from 2 to 1 increased the time from the Elder to the first town visit from %s to %s. With fewer potions, resupplying past the eastern beast took longer.'%(duration(sum(scores['ef0'][1:3])),duration(sum(scores['eg0'][1:3]))),'',
        'The first route targets Rodent Affinity 56 and Critter Affinity 18. The other two target 52 and 21. The third tests more ways to return to the altar for early Heart upgrades during the first rat hunt. It also varies firefly use and critter kills on the way to the Assassin.','',
        '| Seed | Original | Both critter pairs and Samurai training | Extra route search |','|---:|---:|---:|---:|']
    for i,s in enumerate((124,42,731)):
        labels=['tg'+str(i),'ef'+str(i),'ek'+str(i)]
        vals=[read(tag)[3]['estimate'] if tag in scores else 'Incomplete' for tag in labels]
        rows.append('| %s | %s | %s | %s |'%tuple([s]+vals))
    return rows
