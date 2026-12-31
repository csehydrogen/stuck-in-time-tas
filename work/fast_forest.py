"""Offline-only alternative forest route. Uses regular action keys and existing XP model."""
from tas_forest import *
class Trial(Route):
    """Shield life is doubled by the default .50 DefenseParry attribute."""
    def copy(self):
        r=super().copy()
        r.__class__=Trial
        return r
    def step(self,k):
        sh=self.shield
        if sh and k=='T':self.shield=sh*2
        super().step(k)
        if sh and k=='T':self.shield=sh

def replay(s,keys,roll=20):
    z=Trial(s,roll).run(keys)
    if z.failed:raise ValueError((z.pos,z.failed,keys))
    out=s.copy()
    out.update(z.x)
    for k,x in [('RodentAffinity',55*z.burns),('CritterAffinity',75*z.tails),('HandToHand',25*z.trained)]:
        if x:
            out[k,'xp']+=x
            out[k]=skilllevel(out[k,'xp'])
    if level(out[FISH,'R'])>=11 and z.used[FISH,'R']>=1:out['EatThem']=max(out['EatThem'],1)
    return out,z

def pick(s):
    """Return a simulated training prefix and its stage for the current XP."""
    if s['RodentAffinity']<17:
        return farmstart(s),'rats'
    if not s['EatThem']:
        z=train_fisher(s)
        if z:return z,'fisher'
    if s['HandToHand']<13:
        z=train_sc(s)
        if z:return z,'scarecrow'
        return farmstart(s),'rats'
    if s['CritterAffinity']>=5:
        z=west(s)
        if z:return z,'guards' if z.talks else 'west'
    z=eastfarm(s)
    if z:return z,'critters'
    return farmstart(s),'rats'

def western_prefix(s,h):
    z=start(s,10,4,h,3)
    if not z:return None
    # Reserve two southern fireflies for the westbound leg.
    z=Trial(s).run(z.keys[:-1])
    z.run('DDDDWWESSDDDDS EWDDD'+'T'*10+'AA')
    z.stat(99,3,h,order='ERT').run('WWEESSAAAWWWTTWW')
    z.go('E',(70,50),'TT',MANA,'EE',(70,55))
    return z

def west(s):
    opts=[]
    for h in range(7,-1,-1):
        z=western_prefix(s,h)
        if not z or z.failed:continue
        for reserve in (4,6):
            v=z.copy().stat(99,reserve,h,'ERT').go(EAST,'E')
            if v.failed:continue
            for n in (2,4):
                y=v.copy().go(FIRE,'E'*n,(64,58),'T',SOUTH,'EE',(57,60),'E')
                y.go((59,68),'EE',BOTTLE,'E',(59,68),'E',(57,60),'E')
                y.go((52,58),'E',(53,56),'TT',(54,53)).stat(99,reserve,h,'ERT')
                y.go(WEST,'TEE')
                if not y.failed and y.hp<24:y.go('T'*ceil((24-y.hp)/2))
                y.go(BEAST,'T',(48,48),'EEE',GUARD)
                while not y.failed and y.talks<40:
                    r=y.copy().run('R')
                    if r.failed:break
                    y=r
                stage=(7 if y.talks else 6 if y.used[BEAST,'T'] else
                       5 if y.used[WEST,'E']>=2 else 4 if y.used[(53,56),'T']>=2 else
                       3 if y.shield else 2 if y.loot['booze'] else
                       1 if y.used[(57,60),'E'] else 0)
                if y.failed:y=Trial(s).run(y.keys)
                if stage or y.used[(64,58),'T']:
                    merit=(y.talks+2 if y.talks else 1+.13*y.tails)/(y.ticks+120)
                    opts.append((stage,merit,y))
    if opts:return max(opts,key=lambda x:x[:2])[2]

def choose(a):
    if a['PlayerData']['HasPassword']:return None
    z,k=pick(parse(a))
    return decision(z,k,'Forest speed trial')

def elder_prefix(s,h,m):
    # Pick up the key before heading east. First and second rat nests supply
    # enough stat points for both pairs of critters, the barrel and three bats.
    z=start(s,10,4,h,3)
    if not z:return None
    z=Trial(s).run(z.keys[:-1]).go((57,55),'T',SOUTH,'EE')
    z.go('DDDDWWESSDDDDS EEWDDD'+'T'*10+'AA')
    z.stat(99,m,h,order='ERT').run('WWEESSAAAWWWTTWW')
    z.go('E',(70,50),'TT',MANA,'EE',(67,46)).stat(99,m,h,'ERT')
    return z.go((66,46),'E',(65,45),'TTT',(60,46),'EEE',(52,48),'EEE',ELDER,'EEE')

def elder_west(s):
    options=[]
    for h in range(5,-1,-1):
        for m in (5,4,6):
            z=elder_prefix(s,h,m)
            if not z or not z.pots or z.failed:continue
            for early_shield in (False,True):
                y=z.copy()
                if early_shield:y.go((53,56),'TT',(52,58),'E')
                y.go((57,60),'E',(59,68),'EE',BOTTLE,'E',(59,68),'E',(57,60),'E')
                if not early_shield:y.go((52,58),'E',(53,56),'TT')
                y.go((54,53)).stat(99,m,h,'ERT')
                y.go(WEST,'TEE')
                if not y.failed and y.hp<24:y.go('T'*ceil((24-y.hp)/2))
                y.go(BEAST,'T',(48,48),'EEE',GUARD)
                while not y.failed and y.talks<30:
                    t=y.copy().run('R')
                    if t.failed:break
                    y=t
                # An uncompleted fight yields no familiarity. Prefer the
                # original tail-burning route until a clear is affordable.
                if not y.used[BEAST,'T']:continue
                rank=3 if y.talks else 2 if y.used[(48,48),'E'] else 1
                if y.failed:y=Trial(s).run(y.keys)
                options.append((rank,(y.talks+2)/(y.ticks+120),y))
    return max(options,key=lambda item:item[:2])[2] if options else None

def elder_pick(s):
    """Experimental alternative, with the same replay() and XP projection."""
    if s['RodentAffinity']<17 or not s['EatThem'] or s['HandToHand']<11:
        return pick(s)
    if s['CritterAffinity']>=8:
        z=elder_west(s)
        if z:return z,'guards' if z.talks else 'elder'
    if s['CritterAffinity']>=6:
        z=west(s)
        if z:return z,'guards' if z.talks else 'west'
    z=eastfarm(s)
    return (z,'critters') if z else (farmstart(s),'rats')

def elder_choose(a):
    if a['PlayerData']['HasPassword']:return None
    z,k=elder_pick(parse(a))
    return decision(z,k,'Collect the gate key and trade cave bats for potions.')

def test(limit=460,save=False,elder=False):
    import tas_chain_test as chain
    a,rows=chain.initial()
    s=parse(a)
    time=0;prev=''
    for i in range(limit):
        z,kind=elder_pick(s) if elder else pick(s)
        g=level(s[GUARD,'R'])
        s,z=replay(s,z.keys,20)
        s['SpiritControl','xp']+=chain.ff_xp(z)
        s['SpiritControl']=skilllevel(s['SpiritControl','xp'])
        if g>=15 and z.talks:s['RodentCape']=1
        chain.update_forest(a,rows,s,z)
        time+=z.ticks/60
        if i%30==0 or kind!=prev:
            print(i+1,kind,round(time),z.pos,'RCH',s['RodentAffinity'],s['CritterAffinity'],s['HandToHand'],'BHS',z.body,z.heart,z.spirit,'hp',round(z.hp,1),'g',g,z.talks,'t',round(z.ticks/60),flush=True)
            prev=kind
        if g>=20 and z.talks:
            a['PlayerData']['HasPassword']=True
            if save:chain.save_checkpoint(a,i+1,time,'elderforest' if elder else 'fastforest')
            print('password',i+1,round(time));break
    return s
if __name__=='__main__':test()
