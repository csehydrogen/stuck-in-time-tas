"""Recheck entire forest, including exact burn counts and the three changed phases."""
import sys,json,random
import neo_report,sub_audit as audit,sub_west,eight_open
import tas_chain_test as tt, tas_forest as f
from pathlib import Path
def forest(label):
    rows,keys,pipe,metrics,_=audit.read(label)
    before=next(i for i,r in enumerate(rows) if r['kind']=='guards')
    a,data=tt.initial()
    source=random.Random(metrics['seed'])
    roll=lambda:round(source.uniform(14,26))
    combo=[];count=tail=0;mint=1e4
    for row,action in zip(rows[:before],keys[:before]):
        s=sub_west.parse(a)
        out,z=eight_open.replay(s,action['keys'],roll)
        assert not z.failed and z.hp>0 and z.mana>0 and z.keys==action['keys']
        assert abs(z.ticks/60-float(row['game_s']))<.001
        assert abs(z.hp-float(row['HP']))<.001 and abs(z.mana-float(row['MP']))<.001
        assert z.burns+z.loot['rats']==z.used[f.RAT,'T']+z.used[(72,55),'T']
        assert z.tails+z.loot['tails']==sum(n for (p,k),n in z.used.items() if k=='T' and f.elements.get(p) in ('EnemyLvl3','EnemyLvl2'))
        count+=z.burns;tail+=z.tails
        if z.used[f.ELDER,'R'] and z.burns:
            assert z.burns==17 and z.tails==4 and z.used[f.ELDER,'E']==3
            combo.append(row['loop'])
            mint=min(mint,z.low)
        out['SpiritControl','xp']+=tt.ff_xp(z)
        out['SpiritControl']=f.skilllevel(out['SpiritControl','xp'])
        tt.update_forest(a,data,out,z)
    assert out['RodentAffinity']==52 and out['CritterAffinity']==21 and out['PotionAffinity']==2 and out['EatThem']==1 and out['HandToHand']==7
    return dict(loops=before,wall=metrics['menu']+sum(float(i['total_s']) for i in pipe[:before]),rats=count,critters=tail,mixed=combo,minimum_mana_margin=mint if combo else None)
if __name__=='__main__':
    dst=Path('../outputs/Ending3-forest')
    for n in ['wg0','wg1','wg2']:
        data=neo_report.summary(n)
        data['forest']=forest(n)
        data['prior']=forest('nf'+n[-1])
        print(n,data['forest'],data['prior'],flush=True)
        (dst/(n+'-audit.json')).write_text(json.dumps(data,indent=2))
