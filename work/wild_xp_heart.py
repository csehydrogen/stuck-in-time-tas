"""Counterfactual forest prefixes on the same base stats and tile levels."""
import json,random,time
import tas_forest as f,tas_chain_test as tt,sub_forest as sub
from fast_forest import Trial
from math import ceil
from collections import Counter
import math
class Real(Trial):
    def copy(self):
        z=super().copy();z.__class__=Real;return z
    def step(self,k):
        p=self.pos
        e=f.elements.get(p) or ''
        if e.startswith('Fireflies') and not self.s['EatThem'] and k in 'ET':
            n=self.used[p,'E'];cap=int(e[-1])
            if (k=='T' and n==cap-1 and not self.used[p,'T']) or (k=='E' and n>=cap-1 and self.used[p,'T']==1):
                level=f.level(self.s[p,k]+self.x[p,k])
                cost=(88 if k=='T' else 100)/(1+level/20)**.8
                if k=='T':cost/=((1+.5*self.body+.1*min(self.body,self.s['BodyControl']))*(1+self.sword)+.1*self.s['HandToHand'])
                speed=1+.3*self.heart;ticks=math.ceil(cost/speed)
                if self.mana<=cost:self.failed='mana';return
                self.mana-=cost;self.timer=0;self.ticks+=ticks
                self.spent+=cost;self.keys+=k;self.low=min(self.low,self.mana)
                if k=='E':
                    self.add(75*(1+self.s['FireflyFriend']))
                    self.x[p,k]+=(self.roll() if callable(self.roll) else self.roll)*(1 if n else 3)
                self.used[p,k]+=1
                return
        return super().step(k)

N=(60,50)
def boost(s,z,extra=True,aggressive=False):
    if not z or z.failed or s['EatThem']:return
    keys=z.keys
    pairs=[(keys.find(q),q) for q in ('DSTSS','WWEDSSSTSS') if q in keys]
    if not pairs:return
    ix,block=min(pairs)
    head=keys[:ix];tail=keys[ix+len(block):]
    sep=head.rfind('SS')
    if sep<0:return
    end=head[sep+2:]
    if set(end)-set('ETR'):return
    site=head[:sep].rstrip('E')
    prefix=Real(s).run(site)
    if prefix.pos!=N or prefix.failed:return
    need=prefix.used[N,'E']
    if need>2:return
    base=Trial(s).run(head)
    if base.failed:return
    best=None
    for count in [1,2,3] if aggressive else [1,2]:
        pts=base.body+base.heart+base.spirit+count
        n=max(0,ceil((f.total(pts)-prefix.xp)/75))
        if extra:
            branch='E'*(2-need)+'T'+'E'*max(1,n-(2-need))
        else:
            if n>3-need:continue
            branch='E'*n
        t=prefix.copy().run(branch+'SS'+'R'*count+end+'DSTSS')
        if t.failed:continue
        for adjust in (0,1,2):
            a=t.copy().run('E'*adjust+tail)
            if a.failed or a.low<1.5:continue
            if a.burns!=z.burns or a.tails!=z.tails or a.trained!=z.trained:continue
            if best is None or a.ticks<best.ticks:best=a
    return best
def evaluate(label='ek0'):
    rng=random.Random(124)
    roll=lambda:round(rng.uniform(14,26))
    s=f.parse(tt.initial()[0])
    gains=Counter();counts=Counter();examples=[]
    for row in map(json.loads,open('../outputs/Ending3-'+label+'.jsonl',encoding='utf8')):
        if row['kind'] not in ('rats','critters','scarecrow'):break
        original=Trial(s).run(row['keys'])
        for e in (True,False):
            q=boost(s,original,e,True)
            if q:
                k=(bool(e),'viable')
                counts[k]+=1
                d=(original.ticks-q.ticks)/60
                if d>0:
                    k=(bool(e),'saved')
                    gains[k]+=d;counts[k]+=1
                if e:examples.append((round(d,2),row['loop'],s['RodentAffinity'],original.keys,q.keys))
        try:s,z=sub.replay(s,row['keys'],roll)
        except Exception as ex:print('replay mismatch',row['loop'],ex);break
    print(row['loop'],counts,gains)
    for ex in sorted(examples,reverse=True)[:5]:print(ex)
if __name__=='__main__':evaluate()
