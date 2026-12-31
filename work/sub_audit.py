"""Check the offline command stream independently of the route chooser."""
import csv,json,sys,math,itertools
from pathlib import Path
from collections import Counter
import tas_geometry as tg
from tas_city import ASSASSIN,CHANCELLOR,PRIEST,CAPORAL,SAMURAI,NECRO,SEWER,MINE,BONFIRE,DIRECT,VILLAGERS
from tas_late import CRYSTALS,KING,QUEEN
from rapid_sim import OUT,hms
def read(label):
    assert label.isalnum()
    base='Ending3-'+label
    def items(end):
        with (OUT/(base+end)).open(encoding='utf-8-sig') as f:
            if end.endswith('.csv'):return list(csv.DictReader(f))
            if end.endswith('.jsonl'):return [json.loads(x) for x in f]
            return json.load(f)
    logs,keys,pip,metrics,record=[items(x) for x in ('.csv','.jsonl','-pipeline.csv','-pipeline.json','.json')]
    assert record['complete'] and metrics['complete'] and record['resume'] is None
    assert len(logs)==len(pip)==len(keys)==metrics['count']==record['loops']
    assert metrics['seed']>=0 and record['seed']==metrics['seed']
    for i,(r,k,j) in enumerate(zip(logs,keys,pip),1):
        assert int(r['loop'])==k['loop']==int(j['loop'])==i
        assert r['kind']==k['kind']==j['kind']
        assert len(k['keys'])==int(r['steps']) and set(k['keys'])<=set('WASDTER')
        assert float(j['predict_s'])+float(j['prepare'])<=float(r['game_s'])+.001
        assert abs(sum(float(j[n]) for n in ('check_s','elapsed_s','repair','wait_s'))-float(j['total_s']))<1e-6
        assert float(j['elapsed_s'])+.001>=float(r['game_s'])
        assert r['end']=='ok' or r['end']=='mana' and r['kind'] in ('East','Swamp')
    assert abs(sum(float(x['total_s']) for x in pip)+metrics['menu']+metrics['ending']-metrics['total_s'])<1e-5
    final=keys[-1]
    assert final['kind']=='Finish' and logs[-1]['end']=='ok'
    marks=final['checkpoints']
    assert marks[-1]['name']=='Ending 3' and min(marks[-1][n] for n in ('hp','mana'))>0
    pos=(61,51)
    seq=[];count=Counter()
    opened={'Guards','ChancelorBarrels'}
    for ix,k in enumerate(final['keys']):
        if k in DIRECT:
            dx,dy=DIRECT[k]
            p=pos[0]+dx,pos[1]+dy
            e=tg.elements.get(p)
            assert p in tg.terrain and e not in tg.permanent_walls,(ix,p,e)
            if not e:assert math.isfinite(tg.terrain_costs[tg.terrain[p]]),(ix,p)
            if e in tg.conditional_walls:assert e in opened or p in opened,(ix,p,e)
            pos=p
        else:
            seq.append((pos,k));count[pos,k]+=1
            if pos==ASSASSIN and k=='T':opened.add('CastleDoor')
            if pos==(57,55) and k=='T':opened.add('OldManGate')
            if pos in CRYSTALS and k=='T' and all(count[p,'T'] for p in CRYSTALS):opened.add('SecretPassageMountain')
            if pos==(47,7) and k=='E':opened.update(('SecretPassageLeft','SecretPassageRight'))
            if pos==CHANCELLOR and k=='E':opened.add('KingDoor')
            if pos==NECRO and k=='R' and count[NECRO,'T']:opened.add('KingDemon')
            if k=='E' and pos in (MINE,SEWER):pos=MINE if pos==SEWER else SEWER
    assert count[CHANCELLOR,'T']==marks[-1]['fights'] and count[CAPORAL,'T']>=4
    assert count[NECRO,'R']>=final['talks'] and count[QUEEN,'T']>=1
    crystal=min(seq.index((p,'T')) for p in CRYSTALS)
    for boss in (QUEEN,NECRO,SAMURAI,CAPORAL):assert seq.index((boss,'T'))<crystal
    n=max(seq.index((p,'T')) for p in CRYSTALS)
    for goal in [((14,28),'E'),((45,10),'E'),((47,7),'E'),(CHANCELLOR,'E'),((55,66),'E'),(NECRO,'R'),(KING,'T'),(BONFIRE,'E')]:
        n=seq.index(goal,n+1)
    assert seq[-1]==(BONFIRE,'E') and pos==BONFIRE and final['keys'].endswith('E')
    return logs,keys,pip,metrics,record
if __name__=='__main__':
    for label in sys.argv[1:]:
        a,b,c,d,r=read(label)
        print('PASS',label,d['estimate'],len(a),d['match'],b[-1]['checkpoints'][-1])
