"""Sensitivity experiments only. Nonstandard roll distributions are never
reported as candidate runs or used by the controller."""
import sub_sim, rapid_sim as rs, random,sys,json
average=float(sys.argv[1])
seed=124
original=random.Random
class Experimental(original):
    def uniform(self,a,b):
        if a==14 and b==26:
            if average==26:return 26
            return super().uniform(2*average-b,b)
        return super().uniform(a,b)
class Alternative:
    Random=Experimental
rs.random=Alternative
tag='bound'+str(int(average*10))
opts=dict(rod=58,crit=18,hand=8,first=5,begin=17,forest=2,rate=2,west=1,med=0,va=14,hp=1,defense=16,market=1,castle=2,swamp=1,early=0,east=2,pa=2,mk=4)
x=rs.forecast(tag,seed=seed,capture=0,wait=.15,**sub_sim.setup(**opts))
x.update(distribution_sensitivity_only=True,requested_xp_mean=average,ordinary_random_rolls=False)
(rs.OUT/('Ending3-'+tag+'.json')).write_text(json.dumps(x,indent=2))
