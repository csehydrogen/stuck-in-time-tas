"""Synthetic geometry and final route evaluation only."""
import math,sys,time,json
import eight_run as run,fast_city as fc,tas_chain_test as tt,tas_city as c,rapid_finish as rf
from rapid_finish import *
from collections import deque
def geometry():
    t=c.tr
    permit=t.conditional_walls-{'ChancelorBarrels'}
    def reachable(p,opened):
        q=deque([p]);seen={p}
        while q:
            x,y=q.popleft()
            for dx,dy in c.DIRECT.values():
                v=x+dx,y+dy
                if v not in seen and not t.entry_blocked(v,opened):
                    seen.add(v);q.append(v)
        return seen
    lock=reachable(c.ASSASSIN,permit)
    print('closed graph',len(lock),sorted(lock),'open',len(reachable(c.ASSASSIN,t.conditional_walls)))
    for p in (c.PAWN,c.SEWER,c.MINE,c.CHANCELLOR,c.GHOST,(61,51)):
        assert p not in lock
def prefix(label='ek0',idx=747):
    o=json.load(open('../outputs/Ending3-ek0-pipeline.json'))['settings'];run.setup(**o)
    v=fc.view(tt.load_checkpoint(idx,label))
    z,k=run.rs.raid.simple(v)
    print('baseline',k,z.body,z.heart,z.spirit,z.mana,z.hp,z.ticks/60)
    assert k=='Stable'
    pre=c._report(z);pre['_purchased_life']=z.used[c.LIFE,'E']
    return v.a,pre
def trial(a,pre,cls,b,h,s,books,verbose=False):
    j=cls(a,pre)
    try:
        j.grow(b,h,s)
        j.shop(rf._purchases(a,pre))
        j.train_speech()
        if j.research<books:j.maps(books)
        j.crystals()
        j.first_portal=True
        j.finish()
        if (j.p != FIRE or KING not in j.defeated or not j.love or
            level(j.f(NEC, "S")) < 70 or j.hp <= 0 or
            j.hp+j.heals*10 < 8 or j.m < 2500):raise Budget("margins")
        if verbose:
            print('OK',cls.__name__,b,h,s,books,round(j.time,1),j.s,j.heals,j.hp,round(j.m),j.chats,j.nch,j.trips,[(x['name'],x['at'])for x in j.checkpoints],flush=True)
        return j
    except Budget as err:
        if verbose:print('fail',b,h,s,books,j.stage,str(err),'at',round(j.time),j.b,j.h,j.s,j.trips,j.nch,j.hp,int(j.m),flush=True)
def choose(a,pre=None,diagnostic=False):
    if pre is None or not pre.get('ready') or has_crystals(a):return original(a,pre,diagnostic)
    for cls,b,h,s,books in config:
        z=trial(a,pre,cls,b,h,s,books)
        if not z:continue
        plan=z.result('Ending 3','Blood, crystals, slug, wine, king and bonfire',True)
        if diagnostic:plan['_projection']=z
        return plan
    return original(a,pre,diagnostic)
original=rf.choose
def install():
    rf.choose=choose
class Agile(SteadyJourney):
    cap=13
    opening=9
    sweep=25
    def grow(self,body,heart,spirit):
        self.mark("Chancellor")
        for _ in range(90):
            if self.b>=body and self.s>=spirit and self.h>=heart:break
            left=body+heart+spirit-self.b-self.h-self.s
            target=min(left,max(25,int(self.mx()/self.sweep)))
            while (self.hp>5 or self.heals) and self.available()<target:
                self.ch()
                if self.nch>20000:raise Budget("growth cap")
            if self.available()<1:raise Budget("insufficient points")
            before=self.bank()
            self.travel(ALT)
            cost=max(100,before-self.bank())
            while self.available()>0:
                if self.b<33:key='T'
                elif self.s<self.opening:key='E'
                elif self.hp<self.cap and self.b<body:key='T'
                elif self.h<20:key='R'
                elif self.s<14 and self.h>=15:key='E'
                elif self.h<min(heart,self.b*1.6):key='R'
                elif self.s<min(spirit,self.b*.18) and self.b>140:key='E'
                elif self.b<body:key='T'
                elif self.h<heart:key='R'
                elif self.s<spirit:key='E'
                else:break
                own=self.predict(ALT,{'T':'F','R':'S','E':'I'}[key],75)
                reserve=cost+min(450,self.predict(CH,'F',20000))+(35 if self.b<100 else 200)
                if self.bank()<reserve+own:
                    if self.b<body and self.bank()>(cost+120 if self.b<90 else reserve+5):key='T'
                    else:break
                self.point(key)
            self.travel(CH);self.trips+=1
            if self.b>=body and self.s>=spirit and self.h>=heart:break
            while self.m<min(self.mx()*.96,6000) and self.hp>6:
                self.ch()
                if self.nch>20000:raise Budget("weak mana refund")
        if self.s<spirit or self.b<body or self.h<heart:raise Budget("growth incomplete")
        self.farm_safe=self.predict(CH,"F",20000)<self.speed()
        if not self.farm_safe:raise Budget("unsafe late refill")
        self.refill()
        self.mark("Equipped")

class Rush(Agile):
    cap=18
    opening=5
class Guard(Agile):
    cap=16
    opening=7
config=[(Rush,234,375,425,640),(Guard,234,375,425,640),(Rush,220,420,410,900)]
if __name__=='__main__':
    geometry()
    a,p=prefix(sys.argv[1],int(sys.argv[2]))
    for j in (original,choose):
        q=j(a,p,True); z=q.get('_projection')
        print('result',q['seconds'],q['final'],len(q['keys']),q.get('input_taps'),q['stats'],q['mana'],q['hp'],type(z).__name__,int(z.hp+z.heals*10),z.research,z.nch,z.chats,flush=True)
