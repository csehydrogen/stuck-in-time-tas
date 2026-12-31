"""Marginal value of ManaKill on a *copy* of the same simulated checkpoint.
This is strictly a sensitivity test, not a speedrun or a modified real save."""
import tas_chain_test as tt, fast_city as fc, return_burn as rb, json
from rapid_sim import hms,OUT
def trial(rank,idx=484,name='mback40m1'):
    a=tt.load_checkpoint(idx,name)
    assert a['SkillsData']['Skills']['ManaKill']['Lvl']==1
    a['SkillsData']['Skills']['ManaKill']['Lvl']=rank
    elapsed=0
    for i in range(500):
        v=fc.view(a)
        z=rb.farm(v)
        if z is None:
            assert v.skills['RodentAffinity']>=56 and v.skills['CritterAffinity']>=21
            print(idx,rank,i,hms(elapsed),v.skills['RodentAffinity'],v.skills['CritterAffinity'])
            return dict(mana=rank,loops=i,seconds=elapsed,game=hms(elapsed))
        q=rb.Route(v).go(z.keys)
        assert not q.failed and q.used==z.used and q.burned==z.burned
        tt.city_xp(a,v.rows,z,20,True)
        elapsed+=z.ticks/60
    raise RuntimeError('farm not finished')
if __name__=='__main__':
    scores=[trial(i) for i in (0,1,2,3)]
    (OUT/'Ending3-mk-control.json').write_text(json.dumps(scores,indent=2),encoding='utf-8')
