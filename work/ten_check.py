"""Validate new-game forecasts and play the final shopping/combat keys back through the city model."""
import sub_audit as base,ten_run as run,ten_cycle as rc
import tas_city as c, fast_city as fc, tas_chain_test as tt
import collections,json,sys
def verify(name):
    logs,keys,pip,metrics,record=base.read(name)
    last=keys[-1]
    a=tt.load_checkpoint(len(keys)-1,name)
    v=fc.view(a)
    assert a['PlayerData']['ChancelorGhostHasSpoken'] and a['PlayerData']['HasPassword']
    assert v.lv(c.SEWER,'E')>=20 and v.lv(c.SMITH,'R')>=15
    mark=last['checkpoints'][0]
    z=rc.Round(v)
    lowhp=z.hp;lowmana=z.mana
    hero=None
    for i,k in enumerate(last['keys'],1):
        p=z.pos
        if p==c.CHANCELLOR and k=='T' and not hero:hero=[z.body,z.spirit,z.heart,z.hp,z.mana,z.gold]
        if p in c.SHOP and k=='E':
            assert z.used[p,k]<(5 if p in [c.MANA,c.LIFE] else 1)
        if p==c.PAWN and k=='E':
            assert z.loot['hats']+z.loot['tails']+z.loot['rats']>0
        z.go(k)
        assert not z.failed and z.mana>0 and z.hp>0,(name,i,p,k,z.failed)
        lowhp=min(lowhp,z.hp);lowmana=min(lowmana,z.mana)
        if (z.pos==c.CHANCELLOR and z.used[c.CHANCELLOR,'T']==mark['fights'] and
             [z.body,z.spirit,z.heart]==mark['stats'] and abs(z.ticks/60-mark['at'])<.011):break
    else:raise AssertionError('Incomplete castle replay')
    assert round(z.hp,1)==mark['hp'] and abs(z.mana-mark['mana'])<1.01
    assert z.arrival<=5900 and z.used[c.ASSASSIN,'T']>=1 and z.shield==7
    assert z.used[c.MANA,'E']<=5 and z.used[c.LIFE,'E']<=5
    assert z.used[c.CHANCELLOR,'T']>0 and z.used[c.SMITH,'E']==z.forge
    assert z.used[(51,52),'T']==1 and z.used[c.PRIEST,'T']==1
    prefix=i
    pos=z.pos
    life=z.used[c.LIFE,'E'];mana=z.used[c.MANA,'E'];gold=z.gold
    counts=collections.Counter(z.used)
    for k in last['keys'][prefix:]:
        counts[pos,k]+=1
        if k in c.DIRECT:
            dx,dy=c.DIRECT[k]
            pos=pos[0]+dx,pos[1]+dy
        elif k=='E' and pos in (c.MINE,c.SEWER):pos=c.MINE if pos==c.SEWER else c.SEWER
        elif k=='T' and pos==c.ASSASSIN:gold+=10
        elif k=='E' and pos in c.SHOP:
            assert gold>=c.SHOP[pos]
            gold-=c.SHOP[pos]
    assert counts[c.MANA,'E']<=5 and counts[c.LIFE,'E']<=5 and counts[c.BOOTS,'E']<=1
    assert all(n<=int(c.tr.elements[p][-1]) for (p,k),n in counts.items() if k=='E' and (c.tr.elements[p] or '').startswith('Fireflies'))
    assert counts[c.CHANCELLOR,'T']==last['checkpoints'][-1]['fights']
    assert pos==c.BONFIRE
    return dict(seed=metrics['seed'],estimate=metrics['estimate'],loops=len(logs),first_assassin_mana_spent=z.arrival,
                castle_prefix_actions=prefix,castle_prefix_min_hp=round(lowhp,3),castle_prefix_min_mana=round(lowmana,2),
                first_chancellor_stats=hero[:3],chancellor_familiarity_at_start=v.lv(c.CHANCELLOR,'T'),forge=z.forge,
                first_chancellor_hp=round(hero[3],2),first_chancellor_mana=round(hero[4],2),life_buys=counts[c.LIFE,'E'],
                mana_buys=counts[c.MANA,'E'],fire_bat=counts[rc.FIREBAT,'T'],fisher=counts[rc.FISH,'T'],
                east_beast=counts[fc.BEAST,'T'],final_chancellor_kills=counts[c.CHANCELLOR,'T'],final_keys=len(last['keys']),
                final_s=float(logs[-1]['game_s']),end_hp=last['checkpoints'][-1]['hp'],end_mana=last['checkpoints'][-1]['mana'])
if __name__=='__main__':
    for label in sys.argv[1:]:
        print('PASS',label,json.dumps(verify(label)),flush=True)
