"""Check the exact key programs for the new forest section, with the
conservative 14-point familiarity roll used by the route selector."""
from fast_report import PHASE,read
import tas_chain_test as tt,fast_city as fc
from return_burn import Route
from rapid_sim import OUT
import json
from collections import Counter
PHASE['ReturnFarm']=27

def validate(n):
    summary,rows,seq=read(n)
    idx=[j for j,r in enumerate(rows) if r['kind']=='ReturnFarm']
    if not idx:return
    assert idx==list(range(idx[0],idx[-1]+1))
    assert len(idx)>0
    # Reload the synthetic state for the first visit. Roll min 14
    # for every action of the visit. Rebuild subsequent boundary XP
    # from the offline planner's RNG stream in the same order.
    import random
    from tas_forest_test import post_tutorial
    from rapid_burn import replay
    rng=random.Random(summary['seed'])
    roll=lambda:round(rng.uniform(14,26))
    state=post_tutorial()
    import tas_forest as f
    for r,p in zip(rows,seq):
        if r['phase']>6:break
        gl=f.level(state[f.GUARD,'R'])
        state,z=replay(state,p['keys'],roll)
        state['SpiritControl','xp']+=tt.ff_xp(z)
        state['SpiritControl']=f.skilllevel(state['SpiritControl','xp'])
        if gl>=15 and z.talks:state['RodentCape']=1
    # After the password, only completed steps consume random rolls.
    import mk_route as mk
    cfg=mk.setup(mk=int(rows[idx[0]]['ManaKill']),model=1,guard=1)
    fc._paths.clear()
    first=next(j for j,r in enumerate(rows) if r['phase']>6)
    a=tt.load_checkpoint(first,n)
    from contextlib import redirect_stdout
    import io
    with redirect_stdout(io.StringIO()):
        for j in range(first,idx[0]):
            z,kind,p,_=mk.rs.select(a,**cfg)
            assert kind==rows[j]['kind'] and p['keys']==seq[j]['keys'],(n,j,kind)
            v=z.v
            tt.city_xp(a,v.rows,z,roll,True)
            if z.used[fc.ELDER,'R']:
                a['SkillsData']['Skills']['PotionAffinity']['Lvl']=sum(v.lv(fc.ELDER,'R')>=n for n in (8,20,35,47,56))
    real=tt.load_checkpoint(idx[0],n)
    assert a['SkillsData']==real['SkillsData'] and a['ElementData']==real['ElementData'] and a['TerrainData']==real['TerrainData']
    counts=Counter()
    for j in idx:
        r=rows[j]
        v=fc.view(a)
        assert v.skills['RodentCape'] and v.skills['ManaKill']>0
        z=Route(v).go(seq[j]['keys'])
        assert not z.failed and z.pos==f.FIRE and z.hp>0 and z.mana>0,(j,z.pos,z.failed)
        assert abs(z.ticks/60-float(r['game_s']))<.001,(j,z.ticks/60,r['game_s'])
        assert abs(z.hp-float(r['HP']))<.0001 and abs(z.mana-float(r['MP']))<.0001,(j,z.mana,r['MP'])
        assert z.burned['RodentAffinity']==z.burns*55 and z.burned['CritterAffinity']==z.tails*75
        tt.city_xp(a,v.rows,z,roll,True)
        for k in ['RodentAffinity','CritterAffinity']:
            assert a['SkillsData']['Skills'][k]['Lvl']==int(r[k])
        counts[z.burns]+=1
    print(n,'validated',len(idx),'burn counts',dict(counts))
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:validate(n)
