"""In-memory 1x route experiment."""
import rapid_sim as rs, mk_route as mk,sub_city as sc
import argparse
def setup(rod=48,crit=18,hand=7,va=6,castle=0,forest=0,market=0,hp=1,delay=3,swamp=0,rate=2,begin=17,first=5,west=0,prep=0,upgrade=99,after=50,cofarm=0,talk=0,crates=0,fresh=0,trim=0,village=0,**opts):
    cfg=mk.setup(rod,1,rod,crit,1,1)
    cfg.update(hand=hand,villager=va)
    rs.town=sc.Policy(**opts)
    if market:
        import sub_market
        rs.town=sub_market.Policy(hp=hp,delay=delay,prep=prep,upgrade=upgrade,**opts)
    if east := opts.get('east')==2:
        import sub_east
        sc.east_sewer=sub_east.sewer
    if swamp:
        import sub_swamp
        prev=rs.town.play
        def step(v,villager,early):
            s=v.skills
            if (not s['GhostVision'] and s['DefenseEfficiency']>=opts['defense'] and s['ManaKill']>=opts['mk'] and s['VillagerAffinity']>=villager and v.lv(sc.SMITH,'R')>=15):
                a=sub_swamp.drive(v)
                if a:return a,'Swamp'
            return prev(v,villager,early)
        rs.town.play=step
    if castle:
        orig=rs.tt.city_xp
        def city(a,rows,z,roll,spirit=False):
            orig(a,rows,z,roll,spirit)
            if z.used[sc.c.CHANCELLOR,'R']:
                a['SkillsData']['Skills']['ChancellorsGold']['Lvl']=sum(z.v.lv(sc.c.CHANCELLOR,'R')>=n for n in (11,21,31,42,50))
        rs.tt.city_xp=city
        import sub_castle
        rs.raid=sub_castle
        if castle==2:import sub_castle_runway as raid;rs.raid=raid
        if castle==5:import sub_throne as raid;rs.raid=raid
        if castle==4:import sub_short as raid;rs.raid=raid
        if castle==3:import sub_castle_gold as raid;rs.raid=raid
    if crates:
        import sub_crates,sub_throne
        class Raid:
            def simple(self,v):
                if v.lv(sub_crates.CH,'T') or v.lv(sub_crates.A,'T')>=8:
                    return sub_throne.simple(v)
                return sub_crates.fast(v) if crates==3 else sub_crates.simple(v,crates)
        rs.raid=Raid()
    if forest:
        import sub_forest
        rs.wild=sub_forest
    if forest>=2:
        import sub_rapid
        rs.wild=sub_rapid.Planner(first,0,rate,begin,25)
    if forest==3:
        import sub_pairs
        rs.wild=sub_pairs.Late(after,first=first,weight=rate,start=begin,critstart=25)
    if fresh:
        import sub_open
        rs.wild=sub_open.Planner(first,0,rate,begin,fresh)
    if talk:
        import sub_talk
        sub_market.speak=sub_talk.mixed
        if talk==2:
            import sub_speech
            sub_market.speak=sub_speech.mixed
    if cofarm:
        import sub_cofarm
        sub_market.burns=sub_cofarm.burn
        sub_cofarm.mode=cofarm
    if west:
        import sub_west
        rs.wild=sub_west.Planner(rs.wild)
        rs.f.parse=sub_west.parse
        if trim:
            old_pick=rs.wild.pick_late
            def reduced(s,rod,crit,hth):
                z,phase=old_pick(s,rod,crit,hth)
                if phase=='guards' and sub_west.f.level(s[sub_west.GUARD,'R'])>=20:
                    last=z.keys.index('R',len(z.keys.rstrip('R')))
                    z=sub_west.West(s).run(z.keys[:last+1])
                    assert z.talks and z.loot['booze'] and not z.failed
                return z,phase
            rs.wild.pick_late=reduced
    if village:
        import sub_village
        sub_village.install()
    return cfg
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key,d in dict(seed=124,limit=1350,capture=100,rod=48,crit=18,hand=7,va=6,castle=0,forest=0,med=1,defense=8,mk=4,pa=2,early=0,east=1,market=0,hp=1,delay=3,swamp=0,rate=2,begin=17,first=5,west=0,prep=0,upgrade=99,after=50,cofarm=0,talk=0,crates=0,fresh=0,trim=0,village=0).items():p.add_argument('--'+key,type=int,default=d)
    p.add_argument('--label',required=True);p.add_argument('--resume');p.add_argument('--wait',type=float,default=.75)
    opts=vars(p.parse_args())
    run={k:opts.pop(k) for k in ('label','seed','limit','capture','resume','wait')}
    rs.forecast(**run,**setup(**opts))
