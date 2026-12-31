"""Return to the forest with ManaKill. Offline planning only.
python -B mk_route.py --label mtest --rush 36 --mk 1 --seed 124
"""
import rapid_sim as rs, leap_sim as leap, leap_town, rapid_castle as ca, fast_city as fc
import tas_forest as f, tas_city as c
from math import ceil
import argparse
class Rush:
    replay=staticmethod(leap.burn.replay)
    def __init__(self,rush,guard=0):
        self.early=leap.Order(14,0,23,min(46,rush),1)
        self.rush=rush
        self.guard=guard
        self.banned=0
    def pick_late(self,s,rod,crit,hth):
        # Try a real winery/guard route when affordable. Continue raising
        # both affinities if no viable western approach exists yet.
        if s['RodentAffinity']>=max(self.rush,self.banned) and s['EatThem'] and s['HandToHand']>=hth:
            z=None
            if self.guard:
                from return_guard import guard
                z=guard(s)
            if not z:z=leap.rf.sprint_guards(s)
            if z and not z.failed:
                return z,'guards' if z.talks else 'elder'
            self.banned=s['RodentAffinity']+1
        return self.early.pick_late(s,rod=100,crit=100,hth=hth)
class Town:
    def __init__(self,mk,model=0):
        self.standard=leap_town.Policy(12)
        self.mk=mk
        self.model=model
        self.prev=''
    def play(self,v,villager,early):
        v=fc.view(v)
        s=v.skills
        if s['ManaKill']>=self.mk and (s['RodentAffinity']<TARGET[0] or s['CritterAffinity']<TARGET[1]):
            if not self.prev:
                print('RETURN',s['ManaKill'],s['RodentAffinity'],s['CritterAffinity'],s['RodentCape'])
                self.prev='return'
            if self.model==1:
                from return_burn import farm
            else:from mk_burn import farm
            z=farm(v,*TARGET)
            if not z or z.failed or not sum(z.burned.values()):raise ValueError('No farm')
            return z,'ReturnFarm'
        if self.prev=='return':
            print('BACK TO CITY',s['ManaKill'],s['RodentAffinity'],s['CritterAffinity'])
            self.prev='back'
        if v.lv(c.SEWER,'E')>=10 and s['ManaKill']<self.mk and self.mk>=4 and s['ManaKill']>=3:
            return leap_town.talk(v,c.CAPORAL,41),'Mana3'
        return self.standard.play(v,villager,early)
def setup(rush=36,mk=1,rod=56,crit=21,model=0,guard=0):
    global TARGET
    TARGET=rod,crit
    rs.wild=Rush(rush,guard)
    rs.town=Town(mk,model)
    rs.PHASE['ReturnFarm']=27
    return dict(rs.PROFILE,rodent=rod,critter=crit,hand=11,villager=14)
def run():
    p=argparse.ArgumentParser()
    for key,default in dict(rush=36,mk=1,rod=56,crit=21,seed=124,capture=0,model=0,guard=0,limit=1350).items():
        p.add_argument('--'+key,type=int,default=default)
    p.add_argument('--label',required=True);p.add_argument('--resume')
    o=p.parse_args()
    cfg=setup(o.rush,o.mk,o.rod,o.crit,o.model,o.guard)
    rs.forecast(o.label,seed=o.seed,limit=o.limit,capture=o.capture,resume=o.resume,**cfg)
if __name__=='__main__':run()
