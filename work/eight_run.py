"""No game access. Simulate from blank character data, or isolate a segment."""
from ten_run import *
import ten_run as ten
import sub_city as sc
BASE=json.loads((rs.OUT/'Ending3-10h/policy.json').read_text())
BASE.update(w8=0,e8=0,m8=1,f8=0,h8=0,l8=0,n8=0,b8=0)
def setup(w8=0,e8=0,m8=1,f8=0,h8=0,l8=0,n8=0,b8=0,**o):
    cfg=ten.setup(**o)
    if w8:
        import eight_open,sub_west
        if w8>1:
            import eight_open_fast
            rs.wild=eight_open_fast.Planner(35 if w8==2 else w8)
        else:rs.wild=eight_open.Planner(o['hand'])
        rs.f.parse=sub_west.parse
    if f8:
        import eight_head
        rs.wild.prev=eight_head.Planner(when=35 if w8<3 else w8)
    if h8:
        import eight_open_guard as g
        rs.f.parse=g.parse
        rs.wild=g.Planner(rs.wild.prev,h8)
    if w8 and o['pa']<2:
        base=rs.wild.pick_late
        def early(s,rod,crit,hth):
            if s['EatThem'] and s['PotionAffinity']>=o['pa'] and s['RodentAffinity']>=rod and s['CritterAffinity']>=crit and s['HandToHand']>=hth:
                z=g.choice(s,h8) if h8 else eight_open.route(s)
                if z:return z,'guards'
            return base(s,rod,crit,hth)
        rs.wild.pick_late=early
    if e8==2:
        import eight_fuel
        sc.east_sewer=eight_fuel.select
    elif e8:
        import eight_east
        sc.east_sewer=eight_east.pick
    if b8:
        import eight_gate
        eight_gate.install()
    if l8:
        import eight_late_final
        rs.raid=eight_late_final
    if m8>=10:
        import eight_town_sam
        eight_town_sam.fit(o['defense'],m8/10)
    elif m8:
        if m8>1:
            import eight_town_late
            eight_town_late.install(m8)
        else:
            import eight_town
            eight_town.install(m8)
    return cfg
def main():
    p=argparse.ArgumentParser()
    for k,v in BASE.items():p.add_argument('--'+k,type=int,default=v)
    p.add_argument('label');p.add_argument('seed',type=int)
    p.add_argument('--limit',type=int,default=1070)
    p.add_argument('--resume');p.add_argument('--serial',action='store_true')
    opts=vars(p.parse_args())
    label,seed,limit,resume,serial=[opts.pop(t) for t in ('label','seed','limit','resume','serial')]
    assert label.isalnum() and label.isascii() and seed>=0
    if resume or serial:
        rs.forecast(label,seed=seed,resume=resume,capture=100,wait=.15,limit=limit,**setup(**opts))
    else:
        sub_sim.setup=setup
        pipe.stage(label,seed,opts,limit=limit)
if __name__=='__main__':main()
