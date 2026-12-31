"""Practice before the price increases on discovery of the sewer."""
import rapid_sim as rs, sub_market as m, fast_city as fc,tas_city as c
from math import ceil
def train(v,target):
    n=ceil((target*(target+19)*7.5-v.xp(c.MINE,'E'))/20)-1
    opts=[]
    for q in fc.prefixes(v)+m.north(v):
        if q.heart<4:continue
        for s in [4,5,6,7,8]:
            a=q.copy().stats(s=s,h=99,order='ER').go((66,46),'E',c.MINE,'TTT',fc.FLY,'E',(52,48),'EEE',fc.ELDER,'EEE',fc.FLY,'EE')
            if a.failed:continue
            z=c.advance(a,c.MINE,'E',max(1,n))
            if z.used[c.MINE,'E']:opts.append(z)
    return c.best(opts,c.MINE,'E')
def install(target):
    old=rs.town.play
    def play(v,villager,early):
        if v.lv(c.SEWER,'E')<3 and v.lv(c.MINE,'E')<target:
            y=train(v,target)
            if y:return y,'Mine'
        return old(v,villager,early)
    rs.PHASE['Mine']=7
    rs.town.play=play
