"""One continuous, noninteractive offline forecast through tas_run.decide.
Reads archived test data, then works exclusively in memory. No live inputs.
The game does not confirm the projected story flags or resource balances.
"""
import random, argparse, json, time, math
from collections import Counter
from tas_chain_test import initial,city_xp,update_forest,ff_xp,PlannerMeter
from tas_final_chain import advance
import tas_run as run, tas_city as city, tas_forest as forest, tas_io as io, tas_late as late

def forecast(seed=124):
    rng=random.Random(seed)
    roll=20 if seed<0 else lambda:round(rng.uniform(14,26))
    a,rows=initial()
    meter=PlannerMeter()
    meter.start()
    meter.record('tutorial',dict(keys=run.RATS))
    meter.last='' # Tutorial clears the actions in-game.
    timers=Counter(tutorial=56.255)
    previous='';unchanged=0
    for i in range(1,4001):
        fresh=run.signature(a)
        start=time.perf_counter()
        meter.start()
        p=run.decide(a,diagnostic=True)
        meter.record(p['phase'],p)
        action=p['action']
        if '_projection' in p:
            j=p['_projection']
            duration=p['seconds']
            if not p.get('final'):advance(a,j.z,j,roll)
        elif not a['PlayerData']['HasPassword']:
            s=forest.parse(a)
            lv=forest.level(s[forest.GUARD,'R'])
            s,z=forest.replay(s,p['keys'],roll)
            s['SpiritControl','xp']+=ff_xp(z)
            s['SpiritControl']=forest.skilllevel(s['SpiritControl','xp'])
            if z.talks and lv>=15:s['RodentCape']=1
            update_forest(a,rows,s,z)
            if lv>=20 and z.talks and z.loot['booze']:a['PlayerData']['HasPassword']=True
            duration=z.ticks/60
        else:
            v=city.parse(a);z=city._simulate(v,p['keys'])
            if isinstance(z,city.Run):city_xp(a,rows,z,roll,True)
            else:
                s,z=forest.replay(v.s,p['keys'],roll)
                update_forest(a,rows,s,z)
            duration=z.ticks/60
        timers[p['phase']]+=duration
        if action!=previous or i%100==0 or '_projection' in p:
            print('Loop',i,action,'gameplay subtotal',round(sum(timers.values())),'s',flush=True)
        previous=action
        if p.get('final'):
            assert j.love and late.KING in j.defeated and j.p==late.FIRE
            assert p['keys'].endswith('E') and p['mana']>0 and p['hp']>0
            meter.report()
            r=sum(meter.records.values(),Counter())
            total=sum(timers.values())+r['units']*.02+r['wall']
            print(json.dumps(dict(simulation_only=True,seed=seed,normal_loops=i,gameplay_s=dict(timers),
                  typing_s=round(r['units']*.02,2),decisions_s=round(r['wall'],3),summed_s=round(total,2),
                  excluded='Story click delays, GO polling, save checks, real frame drops, retries, final scroll and rendering',
                  model_checkpoints=p['checkpoints']),ensure_ascii=True))
            return
        unchanged=unchanged+1 if fresh==run.signature(a) else 0
        if unchanged>=3 or meter.max_identical>650:raise RuntimeError('Progress guard, loop '+str(i))
    raise RuntimeError('No ending in forecast window')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seed',type=int,default=124,help='Negative uses fixed tile XP of 20')
    forecast(ap.parse_args().seed)
