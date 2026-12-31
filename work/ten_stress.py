"""Sensitivity of the fixed castle prefix to differences in individual tile rolls."""
from ten_check import *
import random
def stress(tag,n=100):
    metrics=verify(tag)
    _,keys,*_=base.read(tag)
    a=tt.load_checkpoint(len(keys)-1,tag)
    v=fc.view(a);text=keys[-1]['keys'][:metrics['castle_prefix_actions']]
    expected=keys[-1]['checkpoints'][0]
    health=[];mana=[];bad=collections.Counter()
    for s in range(-2,n):
        r=random.Random(s)
        z=rc.Round(v);hp=z.hp;mp=z.mana
        for k in text:
            p=z.pos;key='C' if k in c.DIRECT else k
            before=z.used[p,key];lv=z.lv(p,key)
            z.go(k)
            if z.failed:break
            roll=14 if s==-2 else 26 if s==-1 else round(r.uniform(14,26))
            z.x[p,key]+=(roll-14)*(1 if before else 3)/(1+lv//10/3 if key=='R' else 1)
            hp=min(hp,z.hp);mp=min(mp,z.mana)
        if z.failed:bad[str((z.pos,z.failed,z.used[c.CHANCELLOR,'T']))]+=1
        else:
            assert z.pos==c.CHANCELLOR and [z.body,z.spirit,z.heart]==expected['stats']
            health.append(hp);mana.append(mp)
    return dict(label=tag,count=n+2,pass_count=len(health),failures=dict(bad),lowest_hp=round(min(health),4),lowest_mana=round(min(mana),2))
if __name__=='__main__':
    for label in sys.argv[1:]:
        print(stress(label,100),flush=True)
