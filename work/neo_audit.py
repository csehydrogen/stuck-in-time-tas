"""Re-evaluate the east-gate shopping and fight sequence from its key list."""
from neo_east import c,tt,f,fc,Strong,SEWER,PAWN,MANA,VILLAGERS
from sub_audit import read
import random,sys
def run(v,keys,seed=-2):
    rng=random.Random(seed)
    def roll():
        return 14 if seed==-2 else 26 if seed==-1 else round(rng.uniform(14,26))
    ix=keys.index('TTTTTTTTTTAA',16)+12
    w=f.Route(v.s,roll).run(keys[:ix])
    assert w.pos==(70,55) and w.loot['rats']==20 and w.loot['key'] and not w.failed
    z=Strong(v,w);z.opened.add('OldManGate')
    buys=[];end=0;low=z.hp
    for k in keys[ix:]:
        p=z.pos;op='C' if k in c.DIRECT else k
        lv=z.lv(p,op)
        before=z.used[p,op]
        if p in c.SHOP and k=='E':assert before<5 and z.gold>=12
        if p==PAWN and k=='E':assert z.loot['hats'] or z.loot['tails']
        if k=='R' and p in VILLAGERS:assert before<7
        if (k=='E' and p in (c.LIFE,MANA,PAWN)) or p in VILLAGERS and k in 'RT':
            buys.append((list(p),k,z.gold))
        z.go(k)
        low=min(low,z.hp)
        if z.failed:break
        z.x[p,op]+=(roll()-14)*(1 if before else 3)/(1+lv//10/3 if op=='R' else 1)
    return z,low,buys
def eastern(label,count=100):
    logs,keys,pip,m,_=read(label)
    ix=next(i for i,r in enumerate(logs) if r['kind'] in ['East','Sewer'])
    a=tt.load_checkpoint(ix,label)
    source=random.Random(m['seed'])
    for _ in range(sum(len(y['keys']) for y in keys[:ix])):source.random()
    result=[]
    while logs[ix]['kind'] in ['East','Sewer']:
        v=fc.view(a)
        z,low,sales=run(v,keys[ix]['keys'])
        assert abs(z.ticks/60-float(logs[ix]['game_s']))<.001,(label,ix,z.ticks/60,logs[ix]['game_s'])
        assert abs(z.hp-float(logs[ix]['HP']))<.002 and abs(z.mana-float(logs[ix]['MP']))<.002,(label,ix,z.hp,z.mana)
        assert (z.failed or 'ok')==logs[ix]['end']
        passed=0;floor=low
        if not z.failed:
            assert z.pos==SEWER and z.used[SEWER,'E']>0
            for seed in range(-2,count):
                test,hp,_=run(v,keys[ix]['keys'],seed)
                if not test.failed and test.pos==SEWER and test.used[SEWER,'E']==z.used[SEWER,'E']:
                    passed+=1;floor=min(floor,hp)
        tt.city_xp(a,v.rows,z,lambda:round(source.uniform(14,26)),True)
        assert v.lv(SEWER,'E')==int(logs[ix]['Sewer']),(ix,v.lv(SEWER,'E'),logs[ix]['Sewer'])
        result.append(dict(loop=ix+1,level=v.lv(SEWER,'E'),presses=z.used[SEWER,'E'],villagers=sum(z.used[p,'T'] for p in VILLAGERS),
                    speeches=sum(z.used[p,'R'] for p in VILLAGERS),sales=z.used[PAWN,'E'],mana=z.used[MANA,'E'],life=z.used[c.LIFE,'E'],
                    seconds=round(z.ticks/60,3),minimum_hp=round(floor,4),tests=count+2 if not z.failed else 0,passed=passed,
                    shop_log=sales,ended=z.failed or 'ok'))
        ix+=1
    assert v.lv(SEWER,'E')>=10
    return result
def western(tag,count=100):
    import eight_open as e
    logs,keys,pips,m,_=read(tag)
    ix=next(i for i,r in enumerate(logs) if r['kind']=='guards')
    a=tt.load_checkpoint(ix,tag)
    s=e.w.parse(a);rows=c.parse(a).rows
    rng=random.Random(m['seed'])
    for _ in range(sum(len(y['keys']) for y in keys[:ix])):rng.random()
    out=[]
    while logs[ix]['kind']=='guards':
        s=e.w.parse(a)
        text=keys[ix]['keys']
        ok=0;low=99
        for i in range(-2,count):
            r=random.Random(i)
            z=e.West(s,14 if i==-2 else 26 if i==-1 else lambda:round(r.uniform(14,26))).run(text)
            if not z.failed:
                ok+=1;low=min(low,z.hp)
        gl=f.level(s[f.GUARD,'R'])
        s,z=e.replay(s,text,lambda:round(rng.uniform(14,26)))
        s['SpiritControl','xp']+=tt.ff_xp(z)
        s['SpiritControl']=f.skilllevel(s['SpiritControl','xp'])
        if gl>=15 and z.talks:s['RodentCape']=1
        tt.update_forest(a,rows,s,z)
        assert round(z.ticks/60,3)==float(logs[ix]['game_s']) and abs(z.mana-float(logs[ix]['MP']))<=.001,(ix,z.mana,logs[ix]['MP'])
        assert abs(z.hp-float(logs[ix]['HP']))<.002 and z.loot['booze']
        out.append(dict(loop=ix+1,tests=count+2,passed=ok,min_end_hp=round(low,4),talks=z.talks))
        ix+=1
    assert gl>=20 and z.talks
    return out
if __name__=='__main__':
    for tag in sys.argv[1:]:
        for r in eastern(tag):print(tag,{k:v for k,v in r.items() if k!='shop_log'})
