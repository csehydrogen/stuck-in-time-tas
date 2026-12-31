"""Adaptive late game tests. In-memory checkpoints only."""
import ten_court as current
from ten_court import *
from collections import Counter
from time import perf_counter
from random import Random

def initial(start=754,label='tg0',rod=42,crit=10,hand=6,va=14,mk=4,defense=15):
    a=sim.load_checkpoint(start,label)
    for key,lv in (('RodentAffinity',rod),('CritterAffinity',crit),('HandToHand',hand),('VillagerAffinity',va),('ManaKill',mk),('DefenseEfficiency',defense)):
        if lv is not None:a['SkillsData']['Skills'][key]['Lvl']=lv
    return a

def test(seed=124,policy=None,limit=196,trace=10,a=None,**opts):
    import rapid_finish as ff
    rng=Random(seed);begin=perf_counter()
    a=a if a else initial(**opts)
    roll=lambda:round(rng.uniform(14,26))
    counts=Counter();secs=Counter()
    for i in range(limit):
        v=fc.view(a)
        z,k=(policy or current.simple)(v)
        if not z or z.failed:
            print('FAILED',i,k,z.failed if z else None,flush=True);break
        if trace and (i%trace==0 or not counts[k]):
            print(i,k,stat(z),int(sum(secs.values())),v.lv(MANA,'R'),v.lv((92,31),'C'),v.lv(A,'T'),v.lv(CH,'T'),flush=True)
        if k=='Stable':
            pre=c._report(z)
            pre['_purchased_life']=z.used[LIFE,'E']
            p=ff.choose(v.a,pre,True)
            print('FINAL',seed,opts,p['final'],p['seconds'],round(sum(secs.values())+p['seconds']),dict(counts),dict((s,round(t)) for s,t in secs.items()),round(perf_counter()-begin,1),flush=True)
            return v,z,p
        sim.city_xp(a,v.rows,z,roll,True)
        counts[k]+=1;secs[k]+=z.ticks/60
    print('Incomplete',opts,dict(counts),round(sum(secs.values())),flush=True)
    return fc.view(a),z,None
def town(label='d'):
    import json,gzip
    return json.load(gzip.open(f'eight_town{label}.json.gz','rt',encoding='utf8'))
def snapshot():
    """Fixed subproblem at Ghost +130 on town e for a fast regression."""
    import json, gzip
    with gzip.open('eight_late_e_130.json.gz', 'rt', encoding='utf8') as f:
        return json.load(f)


if __name__ == '__main__':
    import argparse
    import ten_run
    import eight_late_final
    parser = argparse.ArgumentParser()
    parser.add_argument('town', nargs='?', default='snapshot')
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--seed', type=int, default=124)
    args = parser.parse_args()
    ten_run.setup(royal=4)
    saved = snapshot() if args.town == 'snapshot' else town(args.town)
    planner = current if args.baseline else eight_late_final
    v,z,result = test(seed=args.seed,policy=planner.simple,a=saved,trace=40)
    if not result or not result['final']:
        raise SystemExit('Projection failed to reach the ending')
