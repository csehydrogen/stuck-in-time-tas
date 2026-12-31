"""Synthetic single-process planner chain. No game input or save creation.
Uses the tutorial fixture and the established forecast's unlock rules.
If present, the archived seed 124 route is a comparison only.
"""
import random,time,sys
from live_policy import _planning,_select,rs
from live_policy_checks import ARCHIVE

def run(seed=124):
    rng=random.Random(seed)
    roll=lambda: round(rng.uniform(14,26))
    f,c,tt=rs.f,rs.c,rs.tt
    a,rows=tt.initial()
    t=time.monotonic()
    match=0
    reference=ARCHIVE if seed==124 else {}
    if not reference:print('No reference comparison for this seed. Checking simulated progress only.')
    for i in range(1,1201):
        with _planning() as cfg:
            result,z,plan,late=_select(a,cfg)
        kind=result['kind']
        if i in reference:
            if result['keys']==reference[i]['keys']:match+=1
            elif match==i-1:print('deviated',i,kind,flush=True)
        if i%50==0 or late:print('step',i,kind,round(time.monotonic()-t,2),flush=True)
        if not a['PlayerData']['HasPassword']:
            s=f.parse(a)
            g=f.level(s[f.GUARD,'R'])
            s,x=rs.wild.replay(s,z.keys,roll)
            assert not x.failed and x.mana>0 and x.hp>0
            s['SpiritControl','xp']+=tt.ff_xp(x)
            s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
            if g>=15 and x.talks:s['RodentCape']=1
            tt.update_forest(a,rows,s,x)
            if g>=20 and x.talks and x.loot['booze']:a['PlayerData']['HasPassword']=True
        elif late is None:
            if z.failed:print('partial',i,z.failed,flush=True)
            tt.city_xp(a,rows,z,roll,True)
            if z.used[rs.city.ELDER,'R']:
                a['SkillsData']['Skills']['PotionAffinity']['Lvl']=sum(z.v.lv(rs.city.ELDER,'R')>=q for q in (8,20,35,47,56))
        else:
            j=late['_projection']
            if result['final']:
                assert j.fuse and j.love and rs.late.KING in j.defeated and j.p==rs.late.FIRE
                assert {rs.late.QUEEN,c.NECRO,c.CAPORAL,c.SAMURAI}<=j.bosses
                assert j.hp>0 and j.m>0
                print('completed',i,'hp',round(j.hp,1),'mana',int(j.m),'time',round(time.monotonic()-t,2))
                if reference:print('exact matches',match,'of',len(reference))
                return
            rs.advance(a,z,j,roll)
    raise AssertionError('Unfinished')
if __name__=='__main__':
    run(int(sys.argv[1]) if len(sys.argv)>1 else 124)
