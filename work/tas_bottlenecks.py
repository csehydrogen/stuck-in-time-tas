"""Standalone offline profiling of the exact live route chooser. No UI, no game writes.
Reports the number of resource-limited training passes preceding each objective.
"""
import tas_rehearse as rehearsal
import tas_run as runner
import tas_city as city
import csv,sys
from collections import Counter
from pathlib import Path
targets={'Necromancer':(city.NECRO,'R'),'City sewers':(city.SEWER,'E'),'Assassin approach':(city.ASSASSIN,'T'),'Chancellor practice':(city.CHANCELLOR,'T')}
def profile(seed):
    original=runner.decide
    rows=[]
    data=Path(__file__).resolve().parent/('timing_%d.csv'%seed)
    with data.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f)
        w.writerow(['loop','action','projected','heart','attempt_end','shortage','completed_target_actions','x','y','actual_model_s'])
        def decide(a,**kw):
            p=original(a,**kw)
            act=p['action']
            n=-1;x=y=None;secs=p['seconds'];h=p.get('heart',0)
            if act in targets:
                z=city._simulate(a,p['keys'])
                n=z.used[targets[act]];x,y=z.pos;secs=z.ticks/60;h=z.heart
            if '_projection' in p:h=p['stats'][2]
            row=[int(a['StatsData']['LoopCounter'])+1,act,p['seconds'],h,p.get('pos'),p.get('failure'),n,x,y,secs]
            w.writerow(row);rows.append(row)
            if len(rows)%25==0:f.flush()
            return p
        runner.decide=decide
        try:rehearsal.forecast(seed)
        finally:runner.decide=original
    for action in dict.fromkeys(r[1] for r in rows):
        group=[r for r in rows if r[1]==action]
        first=next((r[0] for r in group if r[6]>0),None)
        print(action, len(group), round(sum(r[-1] for r in group)), 'meanH',round(sum(r[3] for r in group)/len(group),2),'first',first, 'n_without_target',sum(r[6]==0 for r in group),'seconds_without_target',round(sum(r[-1] for r in group if r[6]==0)),Counter(r[5] for r in group))
if __name__=='__main__':profile(int(sys.argv[1]) if len(sys.argv)>1 else 124)
