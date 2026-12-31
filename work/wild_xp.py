import reward_check as g
g.noop.update(['LaunchTuto2'])
def reset(way=0,friend=0,pwd=0,escaped=0,lv=10):
    g.reset(way=way,friend=friend,haspwd=pwd,escaped=escaped)
    sk=g.entities[198]['Skills']
    for t in ('Villager','Rodent','Critter','Beast','Potion','Rat'):sk[t+'Affinity']={'Lvl':lv,'Factor':.1}
    for t in ('SpiritControl','HandToHand','BodyControl','EatThem','SuperRodent','RodentCape','Medicine','GhostVision'):sk[t]={'Lvl':1}
def obj(j):
    if j in (1281,1435):
        e=g.tile(732,733,734)
        g.run(j,e)
        return e
    info=next((x for x in (j+1,j+2) if g.sname(x).startswith('Infos')),None)
    dep=next((x for x in (j+1,j+2) if g.sname(x).startswith('Deplete')),None)
    return g.tile(j,info,dep)
def trials(seq='T'*14):
    for j in (91,118,138,430,450,509,544,626,705,732,785,795,895,956,1045,1103,1281,1289,1435,1488):
        reset()
        try:
            e=obj(j);events=g.testactions(e,seq)
            print(j,[(idx+1,k['cost'],k['grants']) for idx,k in enumerate(events) if idx==0 or k['grants']!=events[idx-1]['grants']])
        except Exception as e:print(j,str(e)[:140])

from itertools import product
def probe():
    for way in (0,4):
        for j,maxn in [(91,3),(118,1),(430,1),(450,1),(626,1),(705,10),(732,1),(785,1),(895,1),(1045,1),(1103,1),(1281,2),(1289,1),(1435,1),(1488,1)]:
            reset(way=way)
            t=obj(j)
            x=g.testactions(t,'T'*maxn+'TETTT')
            grants=[r['grants']for r in x]
            assert all(a.get('playerXp',0)>0 for a in grants[:maxn]),(j,grants)
            assert not any(grants[maxn:]),(j,grants)
            print('enemy',j,maxn,way,grants[0])
        for escaped in [0,1]:
            for pwd in [0,1]:
                reset(way=way,escaped=escaped,pwd=pwd)
                x=g.testactions(obj(795),'T'*3)
                assert [r['grants'].get('playerXp') for r in x]==[4000 if escaped and pwd else None]*3
        reset(way=way)
        e=obj(138)
        g.inventory.update({232:10,207:2,174:1,258:1})
        x=g.testactions(e,'E'*20)
        total=g.Counter()
        for r in x:total.update(r['grants'])
        assert total['RodentAffinity']==550 and total['CritterAffinity']==150
        assert not any(r['grants'] for r in x[14:])
        print('bonfire',way,dict(total))
    for n in range(1,4):
        for eat in (0,1):
            best=0
            for seq in map(''.join,product('ET',repeat=7)):
                reset()
                f=g.flies(n,eat)
                tape=g.testactions(f,seq)
                mana=sum(x['grants'].get('mana',0) for x in tape)
                assert mana<=500*n
                assert all(not x['grants'].get('mana') and not x['grants'].get('SpiritControl') for x in tape[n:])
                gain=sum(x['grants'].get('playerXp',0) for x in tape)
                if gain>best:best,how=gain,seq
            print('flies',n,eat,best,how)
if __name__=='__main__':probe()
