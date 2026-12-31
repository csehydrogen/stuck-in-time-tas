"""Scripted computer-free speedrun analysis using in-game actions. No live save files."""
import eight_run as prev, argparse, json,sub_pipe as pipe
from eight_run import rs,sub_sim
BASE=json.loads((rs.OUT/'Ending3-8h-attempt/policy.json').read_text())
BASE.update(mix=1,westmix=0,begin4=33,school=3,last=1,sprint=0,newtown=0,extra8=0,agile=0)
def setup(mix=0,westmix=0,begin4=35,school=0,last=0,sprint=0,newtown=0,extra8=0,agile=0,**cfg):
    result=prev.setup(**cfg)
    if mix:
        import neo_blend
        rs.wild=neo_blend.Blend(mix/10 if mix>=5 else mix,westmix,begin4)
    if agile:
        import neo_skip
        neo_skip.install()
    if extra8:
        import neo_pwd
        neo_pwd.install()
    if newtown:
        import neo_east
        prev.sc.east_sewer=lambda v:neo_east.sewer(v,newtown)
    if sprint:
        import eight_head
        rs.wild.prev=eight_head.Planner(first=sprint%10,when=begin4,start=sprint//1000,second=(sprint//10)%100)
    if school==8:
        import neo_mid_bat
        neo_mid_bat.install(8)
    elif school:
        import neo_mid_trade
        neo_mid_trade.install(school)
    if last:
        import neo_box
        rs.raid=neo_box
    return result
def main():
    ap=argparse.ArgumentParser()
    for k,v in BASE.items():ap.add_argument('--'+k,type=int,default=v)
    ap.add_argument('name');ap.add_argument('seed',type=int)
    ap.add_argument('--limit',type=int,default=1010)
    ap.add_argument('--resume');ap.add_argument('--serial',action='store_true')
    opts=vars(ap.parse_args())
    label,seed,limit,resume,serial=[opts.pop(t) for t in ('name','seed','limit','resume','serial')]
    assert label.isascii() and label.isalnum() and seed>=0
    if resume or serial:rs.forecast(label,seed=seed,resume=resume,capture=100,wait=.15,limit=limit,**setup(**opts))
    else:
        sub_sim.setup=setup
        pipe.stage(label,seed,opts,limit=limit)
if __name__=='__main__':main()
