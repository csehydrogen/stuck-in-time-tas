"""One-process, offline, one-times ending forecast. No UI, no real save writes."""
import json,sys,argparse
from pathlib import Path
import sub_pipe as pipe, sub_sim, rapid_sim as rs, tas_chain_test as tt,tas_city as c
import tas_late as l
DEFAULTS=json.loads((rs.OUT/'Ending3-under12/policy.json').read_text())
DEFAULTS.update(royal=1,opening=0,mid=0,westtry=0,easttry=0,earlymine=0,extra=0)
def setup(royal=1,opening=0,mid=0,westtry=0,easttry=0,earlymine=0,extra=0,**settings):
    cfg=original(**settings)
    if royal:
        import ten_royal
        rs.raid=ten_royal
        if royal>=2:
            from types import SimpleNamespace
            rs.raid=SimpleNamespace(simple=ten_royal.fast)
        if royal==3:
            import ten_box_surge
            rs.raid=ten_box_surge
        if royal==4:
            import ten_court
            rs.raid=ten_court
        report=c._report
        def data(z):
            d=report(z)
            if z.used[c.CHANCELLOR,'T']:
                d['_previous']=z.used[c.CHANCELLOR,'T']
                d['_prior']={(p,{'T':'F','E':'I','R':'S','C':'C'}[a]):amt for (p,a),amt in z.x.items() if amt}
            return d
        c._report=data
        init=l.Journey.__init__
        def begin(self,a,z,roll=14):
            init(self,a,z,roll)
            if '_previous' in z:
                self.nch=z['_previous']
                for (p,k),amt in z['_prior'].items():self.fam[p,k]=self.base(p,k)+amt
        l.Journey.__init__=begin
    if opening:
        import ten_first,sub_west
        if opening>9:
            import ten_earlier
            rs.wild.prev=ten_earlier.Planner(opening%10,0,2,18,26)
        else:rs.wild.prev=ten_first.Planner(opening,0,2,18,26)
    if mid:
        if mid>=3:
            import ten_town_combo
            ten_town_combo.install(mid-2)
        else:
            import ten_town
            ten_town.install(mid)
    if extra:
        import ten_hat
        ten_hat.install()
    if easttry:
        import sub_city,ten_cross
        sub_city.east_sewer=ten_cross.seek
    if earlymine:
        import ten_mine
        ten_mine.install(earlymine)
    return cfg
original=sub_sim.setup
def main():
    ap=argparse.ArgumentParser()
    for k,val in DEFAULTS.items():ap.add_argument('--'+k,default=val,type=int)
    ap.add_argument('label');ap.add_argument('seed',type=int)
    ap.add_argument('--resume',default=None);ap.add_argument('--limit',default=1250,type=int)
    ap.add_argument('--serial',action='store_true')
    o=vars(ap.parse_args())
    label=o.pop('label');seed=o.pop('seed');resume=o.pop('resume');limit=o.pop('limit');serial=o.pop('serial')
    assert seed>=0 and label.isascii() and label.isalnum()
    if resume or serial:
        rs.forecast(label,seed=seed,resume=resume,limit=limit,capture=100,wait=.15,**setup(**o))
    else:
        sub_sim.setup=setup
        pipe.stage(label,seed,o,limit=limit)
if __name__=='__main__':main()
