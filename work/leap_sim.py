"""Offline only. Compare alternate progression orders from the pilot tutorial snapshot."""
import rapid_sim as rs, rapid_burn as burn, rapid_forest as rf, tas_forest as f
import rapid_city as town, fast_city as fc
import argparse
from math import ceil
class Order:
    replay=staticmethod(burn.replay)
    def __init__(self,split=12,hand1=5,second=30,fish=45,method=0):
        self.split=split; self.hand1=hand1;self.second=second;self.fish=fish;self.method=method
    def pick_late(self,s,rod,crit,hth):
        z,k=self.plan(s,rod,crit,hth)
        if getattr(self,"fire",False) and k in ("critters","rats","scarecrow","fisher") and not z.failed:
            import leap_fire
            q=leap_fire.improve(s,z)
            if q.ticks+24<z.ticks and q.hp>.4 and q.low>2 and q.pos==z.pos:
                print("Firefly XP",k,z.heart,q.heart,z.ticks,q.ticks,flush=True)
                return q,k
        return z,k
    def plan(self,s,rod,crit,hth):
        a=s['RodentAffinity']
        if a<self.split:return rf.rats(s),'rats'
        if a>=self.fish and not s['EatThem']:
            y=rf.train_fisher(s)
            if y:return y,'fisher'
        goal=hth if a>=self.second else self.hand1
        if s['HandToHand']<goal:
            y=None
            if self.method and (self.method==1 or s['HandToHand']>=self.hand1):
                import leap_forest
                y=leap_forest.east_sc(s)
            y=y or rf.race_sc(s) or rf.train_sc(s)
            if y:return y,'scarecrow'
        if a>=rod and s['CritterAffinity']>=crit and s['EatThem'] and s['HandToHand']>=hth:
            y=rf.sprint_guards(s)
            if y:return y,'guards' if y.talks else 'elder'
        z=burn.burn(s,late=True) if 35<=a<rod else rf.fastfarm(s,1.6 if a<rod else 30)
        if not z and s['HandToHand']>=2:z=rf.eastfarm(s)
        if z and z.burns+z.tails>0:
            if a<15 and z.burns<10:
                y=rf.rats(s)
                if (z.burns+z.tails)/(z.ticks+90) < y.burns/(y.ticks+90):return y,'rats'
            return z,'critters'
        return rf.rats(s),'rats'
def main():
    ap=argparse.ArgumentParser()
    for key,default in dict(seed=124,split=12,hand1=5,second=30,fish=45,method=0,rod=56,crit=21,hand=11,town=16,city=0,castle=0,fire=0,limit=1250,capture=0).items():
        ap.add_argument('--'+key,type=int,default=default)
    ap.add_argument('--label',required=True)
    ap.add_argument('--resume')
    o=ap.parse_args()
    if o.split:rs.wild=Order(o.split,o.hand1,o.second,o.fish,o.method)
    if o.fire:rs.wild.fire=True
    if o.city:
        import leap_town
        rs.town=leap_town.Policy(o.city)
    if o.castle:
        import leap_castle
        rs.raid=leap_castle
    config=dict(rs.PROFILE,rodent=o.rod,critter=o.crit,hand=o.hand,villager=o.town)
    rs.forecast(o.label,seed=o.seed,resume=o.resume,capture=o.capture,limit=o.limit,**config)
if __name__=='__main__':main()
