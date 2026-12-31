"""Reproduce a 1x offline forecast from the archived tutorial observations.

Default settings are exported by eight_report to outputs/Ending3-8h-attempt/policy.json.
Each run starts in a new Python process. No game or desktop activity is performed.
"""
import argparse,json,time
from pathlib import Path
from sub_audit import read,OUT
from sub_pipe import stage
import sub_sim,rapid_sim,eight_run,ten_check

def parameters():
    return json.loads((OUT/'Ending3-8h-attempt'/'policy.json').read_text(encoding='utf-8'))

def controller():
    """Return a freshly configured offline phase selector. Call once per process."""
    config=eight_run.setup(**parameters())
    previous=None
    def pick(snapshot):
        nonlocal previous
        loop=snapshot['StatsData']['LoopCounter']
        # A restart or an independent checkpoint may have a different tile history.
        if previous is None or loop!=previous+1:
            rapid_sim.city._paths.clear()
        previous=loop
        z,kind,plan,j=rapid_sim.select(snapshot,**config)
        return dict(name=kind,keys=plan['keys'],final=kind=='Finish',
                    estimated_s=j['seconds'] if j else z.ticks/60,checkpoints=plan.get('checkpoints',[]))
    return pick

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,default=124)
    parser.add_argument('--audit',metavar='LABEL',help='Check a completed forecast instead of running another one')
    a=parser.parse_args()
    if a.seed<0:parser.error('Use a nonnegative random seed')
    if a.audit:label=a.audit
    else:
        label='eightrepeat'+str(a.seed)+'x'+str(time.time_ns())
        print('offline label',label,flush=True)
        sub_sim.setup=eight_run.setup
        stage(label,a.seed,parameters())
    _,keys,_,m,_=read(label)
    print('Verified',label,'seed',m['seed'],'1x estimate',m['estimate'],'serial',m['sequential_hms'])
    print('Ending',keys[-1]['checkpoints'][-1])
    print('Replay',ten_check.verify(label))
if __name__=='__main__':main()
