"""Alternate prefix for the two nests. Only uses the player's spendable altar points."""
from sub_rapid import Trial,f,rf,sub
import sub_open as op, eight_open_fast as of
from functools import lru_cache
def head(s,old):
    i=old.keys.index('DSTSS') if 'DSTSS' in old.keys else 0
    if not i or old.used[f.RAT,'T']!=10:return old
    q=Trial(s).run(old.keys[:i])
    if q.failed or q.pos!=f.ALT:return old
    target=q.body,q.spirit,q.heart
    rest=old.keys[i:]
    candidates=[]
    for n in (2,3,4,5,6,7,8,10):
        z=Trial(s).run('WD'+'T'*n+'AA')
        if z.failed:continue
        for j,k in [(0,0),(0,1),(1,0)] if n<10 else [(0,0),(1,0)]:
            a=z.copy().run('E'*j+'SS')
            if a.failed:continue
            for b in (0,1) if target[0]>=1 and n<10 else (0,):
                v=a.copy().stat(b,0,min(target[2],a.pts-b),'RT')
                if n<10 and not v.failed:
                    v.run('WW'+'E'*k+'DD'+'T'*(10-n)+'AA')
                if v.failed:continue
                for e in ([0,1] if n<10 else [0]):
                    x=v.copy()
                    if n<10:x.run('E'*e+'SS')
                    x.stat(*target,'RTE')
                    if x.failed or (x.body,x.spirit,x.heart)!=target or x.ticks>=q.ticks:continue
                    if x.hp<q.hp or x.mana<q.mana-215:continue
                    candidates.append(x)
    for r in sorted(candidates,key=lambda x:x.ticks):
        v=r.run(rest)
        if not v.failed and v.ticks+1<old.ticks and v.low>=2 and v.burns==old.burns and v.tails==old.tails:return v
    return old
def speed(z,s):
    if not z or z.failed or not z.burns:return z
    k=z.keys
    for turn in ['DSTSSEEE','DSTSSEE','DSTSS E','WWEESS','DDDEEWD','AAAWWWT TWWEEE']:
        turn=turn.replace(' ','')
        if turn not in k:continue
        w=Trial(s).run(k.replace(turn,turn.replace('E','',1),1))
        if not w.failed and w.low>=2 and w.burns==z.burns and w.tails==z.tails and w.ticks<z.ticks:
            z=w;k=z.keys
    return z
class Planner(of.More):
    def __init__(self,first=5,when=35,start=18,second=26):
        super().__init__(when,when)
        self.first=first
        self.start=start
        self.critstart=second
    def pick_late(self,s,rod,crit,hth):
        z,p=super().pick_late(s,rod,crit,hth)
        if p in ('rats','critters','scarecrow') and s['RodentAffinity']>=5:
            z=head(s,speed(z,s))
        return z,p
if __name__=='__main__':
    import sys,tas_chain_test as tt,random,time
    z=Planner(*map(int,sys.argv[1:]))
    rng=random.Random(124)
    t=0;prev='';a=tt.initial()[0];s=f.parse(a)
    for i in range(1,650):
        q,k=z.pick_late(s,52,21,7)
        if k=='elder':break
        s,q=z.replay(s,q.keys,lambda:round(rng.uniform(14,26)))
        t+=q.ticks/60+.15
        if k!=prev:print(i,k,s['RodentAffinity'],s['CritterAffinity'],s['HandToHand'],int(t),flush=True)
        prev=k
    print(i,'time',t,flush=True)
