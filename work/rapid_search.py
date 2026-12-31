"""Probe beginning of final growth from previously simulated training states."""
import rapid_castle as r,rapid_sim as s,rapid_finish as end
from rapid_late import RapidJourney
import json,sys
def inspect(name):
    x=json.load(open(s.OUT/('Ending3-'+name+'.json')))
    a=s.tt.load_checkpoint(x['loops']-1,name)
    v=r.fc.view(a)
    valid={}
    for z in r.rescue(v)[0]:
        for _ in range(3):
            if z.failed:break
            if z.bank()>1150 or z.gold>=12:
                for u in r.post(z,v.lv(r.CH,'T')):
                    trial=u.copy().go('T'*12)
                    k=trial.used[r.CH,'T']
                    if k<4 or u.shield<7:continue
                    sig=(u.body,u.spirit,u.heart,u.forge,k,u.health,int(u.bank()/250))
                    if sig not in valid or valid[sig].ticks>u.ticks:valid[sig]=u
            z=z.copy().go('T')
    possible=[]
    for sig,u in valid.items():
        pre=r.c._report(u)
        for cls in (end.SteadyJourney,RapidJourney):
            j=cls(v.a,pre)
            try:j.grow(150,80,22)
            except end.Budget:pass
            if j.b>=100 and j.h>=40:possible.append((j.time,sig,cls.__name__,u))
    print(name,'states',len(valid),'viable',len(possible))
    for t,sig,cls,u in sorted(possible,key=lambda item:item[0])[:6]:
        print(round(t),sig,cls,round(u.ticks/60))
if __name__=='__main__':
    for n in sys.argv[1:]:inspect(n)
