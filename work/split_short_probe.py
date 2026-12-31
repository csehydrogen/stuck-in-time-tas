"""Offline comparison of one or two ending loops from archived snapshot 733.

Run python -B split_short_probe.py for the comparison. A stat tuple is
(Body, Heart, Spirit, map research). In the two-loop cases, the second
route's normal prefix is replanned after applying permanent progress.
"""
from pathlib import Path
import json, re, bisect, sys
import live_policy as lp
from pilotcheck import read_snapshot
import neo_skip as ns
from rapid_finish import CH, NEC, Budget, level, KING, FIRE, has_crystals, _purchases
from tas_io import changes
import rapid_sim as rs
import tas_city as c
import tas_late as late

class SplitRush(ns.Rush):
    def partial_speech(self,goal):
        # Same reserve calculation as rapid_late but return after a bounded
        # number of conversations. Do not alter stored XP to simulate a split.
        self.mark("Necromancer")
        while self.chats < goal and level(self.f(NEC,"S")) < 70:
            self.travel(NEC)
            pair=NEC,CH
            if pair not in self.paths:self.paths[pair]=self._trunk(CH)
            pos,reserve=NEC,900
            for k,nxt in self.paths[pair]:
                tile=late.t.elements[pos]
                fight=tile in late.BLOCK and pos not in self.defeated
                if fight:reserve+=self.predict(pos,"F",late.BLOCK[tile][0])
                if k=="E":reserve+=self.predict(pos,"I",800)
                else:
                    cost=late.t.crossing(pos,self.boots,self.research,fight or pos in self.defeated)
                    reserve+=self.predict(pos,"C",cost)
                pos=nxt
            initial=self.chats
            while self.m>reserve and self.chats<goal and level(self.f(NEC,"S"))<70:
                self.act("R",300)
                self.chats+=1
            if initial==self.chats:raise Budget("insufficient speech budget")
            self.travel(CH)
            self.refill()
            self.refills+=1
        self.mark("Partial speech")

def approach(a):
    with lp._planning() as cfg:
        z,kind=rs.raid.simple(rs.city.view(a))
        if kind!='Stable':raise Budget('approach '+str(kind))
        pre=c._report(z)
        pre['_purchased_life']=int(z.used[c.LIFE,'E'])
        return z,pre

def trial(a,pre,stats,mode,limit=0):
    b,h,s,books=stats
    j=SplitRush(a,pre)
    j.grow(b,h,s)
    if mode=='grow':return j
    j.shop(_purchases(a,pre))
    if limit:j.partial_speech(limit)
    elif mode!='crystals':j.train_speech()
    if mode=='speech':return j
    if j.research<books:j.maps(books)
    if not has_crystals(a):
        j.crystals()
        j.first_portal=True
    if mode=='crystals':return j
    if mode!='finish':raise ValueError(mode)
    j.finish()
    if (j.p != FIRE or KING not in j.defeated or not j.love or
        level(j.f(NEC, "S")) < 70 or j.hp <= 0 or
        j.hp+j.heals*10 < 8 or j.m < 2500):raise Budget("margins")
    return j

def summary(j):
    k=''.join(j.path)
    return dict(play=round(j.time,1),checks=[(x['name'],x['at']) for x in j.checkpoints],
        stats=[j.b,j.h,j.s],len=len(k),taps=len(changes('',k)),nch=j.nch,chats=j.chats,mp=round(j.m),hp=round(j.hp,2))

def estimate(q):
    # Bound edit costs using the prior run's empirical rates by group index
    # and by expanded length. Estimate blank-to-route cost for each, i.e.
    # presume a free clear between loops. No duplicated cost for clearing.
    k=''.join(q.path)
    rates=[.088,.15,.203,.454,.45,1.014,.537,.633,.769]
    bins=[414,571,637,715,972,1103,1356,1382]
    pergroup=0
    for g,mo in enumerate(re.finditer(r'(.)\1*',k)):
        n=len(mo[0])
        pergroup+=(n//10+n%10)*rates[bisect.bisect_right(bins,g)]
    bounds=[(1197,92/1044),(3620,115/767),(10817,195/960),(12182,166/366),(14648,244/603),(16387,217/416),(17293,0.60),(17774,0.60),(19065,172/292),(21005,205/410),(23046,242/430),(24487,150/262),(24940,76/120),(100000,589/766)]
    n=acc=0
    bylength=0.
    steps=changes('',k)
    for key,x in steps:
        while acc>=bounds[n][0]:n+=1
        bylength+=bounds[n][1]
        acc+=10 if x else 1
    bylength+=max(0,min(1,(len(k)-16387)/1387))*250
    play=q.time*1541/1463.95
    return {'actions':len(k),'taps':len(steps),'play':round(q.time),'adjusted':round(play),'input_a':round(pergroup),'input_b':round(bylength),'est':round(play+(bylength+pergroup)/2),'groups':g+1}

def testpair(mode,first,limit,second,roll=14):
    a=source()
    z,pre=approach(a)
    j=trial(a,pre,first,mode,limit)
    rs.advance(a,z,j,roll)
    z2,pre2=approach(a)
    q=trial(a,pre2,second,'finish')
    k1=''.join(j.path);k2=''.join(q.path)
    if not q.love or q.p!=FIRE or not k2.endswith("E"):raise AssertionError("ending")
    t1=estimate(j);t2=estimate(q)
    return dict(mode=mode,first=first,limit=limit,second=second,roll=roll,approach=int(pre2['seconds']),edits=sum(x[0]=='BACK' for x in changes(k1,k2)),one=t1,two=t2,est=t1['est']+t2['est'],chats=j.chats+q.chats)

def source():
    path=Path(__file__).resolve().parents[1]/'outputs/Ending3-v0-live/f/733/before.save'
    return read_snapshot(path)[0]

def probe(mode,stats,roll=14):
    a=source()
    z,pre=approach(a)
    j=trial(a,pre,stats,mode)
    print('first',summary(j),flush=True)
    rs.advance(a,z,j,roll)
    z2,pre2=approach(a)
    print('next',pre2['seconds'],len(pre2['keys']),pre2['body'],pre2['heart'],pre2['spirit'],pre2['mana'],pre2['hp'],flush=True)
    for sts in [(234,215,550,640),(234,375,425,640),(200,215,410,640),(220,215,410,640),(165,165,435,640),(170,190,475,640)]:
        try:q=trial(a,pre2,sts,'finish')
        except Budget as ex:print('fail',sts,str(ex),flush=True);continue
        print('second',sts,summary(q),flush=True)

def compare():
    """Project two real lists, assuming the old one can be cleared for free."""
    a=source()
    z,pre=approach(a)
    for stats in ((234,375,425,640),(234,215,550,640),(234,230,550,640)):
        print(json.dumps(dict(mode='single',first=stats,one=estimate(trial(a,pre,stats,'finish')))),flush=True)
    for mode,first,n,second,roll in [
        ('crystals',(234,200,410,640),0,(234,215,550,640),14),
        ('speech',(234,215,425,0),0,(200,215,410,640),14),
        ('crystals',(234,200,410,640),3000,(170,190,475,640),14),
        ('crystals',(234,200,410,640),3000,(170,190,475,640),20),
        ('speech',(234,215,425,0),5300,(165,165,435,640),20),
    ]:
        print(json.dumps(testpair(mode,first,n,second,roll)),flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:compare()
    else:probe(sys.argv[1],tuple(map(int,sys.argv[2:6])),int(sys.argv[6]) if len(sys.argv)>6 else 14)
