from wild_xp_heart import *
rng=random.Random(124)
roll=lambda:round(rng.uniform(14,26))
s=f.parse(tt.initial()[0])
out=Counter();ex={}
for row in map(json.loads,open('../outputs/Ending3-nf0.jsonl',encoding='utf8')):
 if row['loop']>476:break
 keys=row['keys'];z=Real(s); spots=[];alts=[]
 for idx,k in enumerate(keys):
    if z.failed:break
    if z.pos in [f.EAST,f.SOUTH,N] and k not in 'ET': spots.append((idx,z.copy()))
    if f.elements[z.pos]=='AltarGreen' and k in 'WASD':alts.append((idx,z.copy()))
    z.step(k)
 if z.failed:out['fail']+=1
 else:
    for idx,v in spots:
        p=v.pos;need=int(f.elements[p][-1])-1-v.used[p,'E']
        if need<0:continue
        candidate=next(((i,a) for i,a in alts if i>idx),None)
        if not candidate:continue
        i,a=candidate
        if a.pts>0:continue
        count=max(1,ceil((f.total(a.heart+a.body+a.spirit+1)-a.xp)/75)-need)
        out[p,'eligible']+=1
        b=v.run('E'*need+'T'+'E'*count+keys[idx:i]+'R')
        for k in keys[i:]:
            if b.failed:break
            if f.elements[b.pos]=='AltarGreen' and k=='R' and not b.pts:continue
            b.step(k)
        if b.failed or b.heart<z.heart:out[p,b.failed]+=1;continue
        out[p,'valid']+=1
        d=(z.ticks-b.ticks)/60
        if p not in ex or d>ex[p][0]:ex[p]=(d,row['loop'],b.keys)
        if d>0:
            out[p,'saves']+=1;out[p,'gain']+=d
            needed=ceil((f.total(a.heart+a.body+a.spirit+1)-a.xp)/75)
            base=Real(s).run(keys[:idx]+'E'*(need+1)+keys[idx:i]+'R')
            for k in keys[i:]:
                if base.failed:break
                if f.elements[base.pos]=='AltarGreen' and k=='R' and not base.pts:continue
                base.step(k)
            print('faster',row['loop'],p,d,'needed',needed,'available',need+1,'normal E gain',(z.ticks-base.ticks)/60,base.failed,base.burns)
 s,z=sub.replay(s,keys,roll)
print(out)
for p,a in ex.items():print(p,a[:2])
