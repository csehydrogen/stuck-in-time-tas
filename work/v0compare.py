"""Compare one Stuck in Time route with two save snapshots supplied by a caller.

Never discovers game files or writes snapshots. Movement trains the tile LEFT.
Every result describes evidence for a prefix of the given keys, not unique
recovery of an arbitrary input sequence. Repeated actions can overlap in XP.
"""
from collections import Counter
from pathlib import Path
import json
import math
import zlib

D = {'W':(0,-1),'A':(-1,0),'S':(0,1),'D':(1,0)}
F = {'T':'FXp','R':'SXp','E':'IXp','C':'CXp'}
WORDS = {'C':'cross','E':'interact','R':'speak','T':'fight'}
K = dict(up='W',left='A',right='D',down='S',fight='T',speak='R',interact='E')
MINE, SEWER = (65,45), (72,28)
KING=(63,3)
BONFIRES = {(66,56),(12,33),(14,33)}
SC = {(58,47),(29,58)}
ALTARS = {(60,52),(70,55),(67,46),(76,30),(54,53),(40,53),(94,59),(54,9)}
FIGHT_LIMIT={(62,50):10,(72,55):10,(30,54):10,MINE:3,
             (67,52):2,(70,50):2,(53,56):2,(42,54):2,(86,58):2,
             (61,53):1,(57,55):1,(64,58):1}
FLIES = {(60,50),(61,55),(57,53),(69,56),(70,53),(67,50),(60,46),
         (52,48),(57,60),(59,68),(48,48),(31,57),(34,57),(79,52),
         (94,55),(96,55),(97,56),(68,67),(82,72),(89,81)}
NAMES = {(61,51):'start',(62,50):'nest',(72,55):'east nest',(60,52):'altar',
         (61,53):'fence',(70,55):'east altar',(58,47):'scarecrow',
         (66,56):'bonfire',(59,59):'fisher',(67,52):'critters',
         (70,50):'critters',MINE:'mine',SEWER:'sewer',
         (93,27):'assassin',(63,12):'chancellor',(88,78):'necromancer',
         KING:'king',**{p:'altar' for p in ALTARS}}
EPS=1e-4

def _read(data):
    if isinstance(data,dict):return data
    if isinstance(data,str) and data.lstrip().startswith('{'):return json.loads(data)
    if isinstance(data,(str,Path)):data=Path(data).read_bytes()
    if not isinstance(data,(bytes,memoryview,bytearray)):raise TypeError('Expected decoded save, bytes or a path')
    data=bytes(data)
    if not data.lstrip().startswith(b'{'):data=zlib.decompress(data)
    return json.loads(data.rstrip(b'\0'))

def _keys(x):
    if isinstance(x,str):s=''.join(x.upper().split())
    else:
        s=''.join(a if isinstance(a,str) else K[a['Type'].split('_')[-1].lower()]*int(a.get('RepeatNumber',1)) for a in x)
    if not set(s)<=set('WASDTER'):raise ValueError('Pass expanded WASDTER actions')
    return s

def _lv(x):
    return int(math.sqrt((8*max(0,x)+5415)/60)-9.5)

def _num(x):
    return int(round(x)) if abs(round(x)-x)<EPS else round(x,4)

def _skill(a):
    out={}
    for k,x in a.get('SkillsData',{}).get('Skills',{}).items():
        if isinstance(x,dict) and 'Lvl' in x and 'Xp' in x and x.get('Type','Skill')=='Skill':
            out[k]=x['Xp']+sum(math.floor(150*(1+i**1.2)) for i in range(int(x['Lvl'])))
    return out

def _grid(a):
    rows={}
    for group in ('ElementData','TerrainData'):
        rows[group]={(int(t['X']),int(t['Y'])):t for t in a.get(group,[])}
    return rows

def _delta(b,a):
    delta=Counter();origin=Counter();layers={};spoken={}
    for layer in ('ElementData','TerrainData'):
        old=b[layer]
        for pos,r in a[layer].items():
            t=old.get(pos,{})
            if layer=='ElementData' and 'TT' in t and 'TT' in r:
                spoken[pos]=int(r['TT']-t['TT'])
            for k,name in F.items():
                n=t.get(name,0)
                if n:origin[pos,k]+=n
                d=r.get(name,0)-n
                if abs(d)>EPS:
                    delta[pos,k]+=d
                    layers[pos,k]=layer[:-4] if (pos,k) not in layers else 'Both'
        for pos in old.keys()-a[layer].keys():
            for k,name in F.items():
                if old[pos].get(name,0):
                    delta[pos,k]-=old[pos][name]
                    layers[pos,k]=layer[:-4]
    return delta,origin,layers,spoken

def _trace(keys,origin,delta,skills):
    p=(61,51);sewer=origin[SEWER,'E'];seen=Counter()
    for k in keys:
        a='C' if k in D else k
        src=p;seen[p,a]+=1
        if a=='C':
            dx,dy=D[k];p=p[0]+dx,p[1]+dy
        elif k=='E':
            if p==MINE and _lv(sewer)>=10:p=SEWER
            elif p==SEWER:
                if _lv(sewer)>=20:p=MINE
                sewer+=min(60 if seen[src,a]==1 else 20,max(0,origin[SEWER,'E']+delta[SEWER,'E']-sewer))
        # Fighting after a stack has been depleted produces no familiarity.
        no_fxp = a=='T' and (seen[src,a]>FIGHT_LIMIT.get(src,10**9)
                    or (src in FLIES and not skills.get('EatThem',{}).get('Lvl',0)
                        and not delta[src,a]))
        yield src,k,a,p,no_fxp

def _fits(lo,hi,n,x,k,tt):
    if not (lo-EPS<=x<=hi+EPS):return False
    if k=='R':return tt is None or n==tt
    if abs(x-round(x))>EPS:return False
    return n!=1 or round(x)%3==0

def compare(before,after,keys):
    """Return JSON-compatible, 1-based action diagnostics and prefix lengths."""
    old,new=_read(before),_read(after)
    text=_keys(keys)
    d,origin,layer,spoken=_delta(_grid(old),_grid(new))
    b,a=_skill(old),_skill(new)
    gains={k:_num(a[k]-b[k]) for k in a.keys() & b.keys() if abs(a[k]-b[k])>EPS}
    loop0=old.get('StatsData',{}).get('LoopCounter')
    loop1=new.get('StatsData',{}).get('LoopCounter')
    loops=int(loop1-loop0) if None not in (loop0,loop1) else None
    trace=list(_trace(text,origin,d,old.get('SkillsData',{}).get('Skills',{})))
    old_player=old.get('PlayerData',{})
    player=new.get('PlayerData',{})
    flags=[]
    for flag in ('SlayedKingThisLoop','EscapedLoop'):
        if player.get(flag) and flag in old_player and not old_player[flag]:
            flags.append(flag)
    # An ending may be saved before the final XP award. Accept a no-XP event
    # only if its own flag has actually changed, never from the plan alone.
    confirmed={}
    if flags:
        for j,(p,k,t,end,skip) in enumerate(trace):
            if p==KING and k=='T' and 'SlayedKingThisLoop' in flags:
                confirmed[j+1]='SlayedKingThisLoop'
            elif j==len(trace)-1 and p in BONFIRES and k=='E' and 'EscapedLoop' in flags:
                confirmed[j+1]='EscapedLoop'
            if j+1 in confirmed and not d[p,t]:
                trace[j]=(p,k,t,end,True)
    counts=Counter();ranges={};bad={p for p,x in d.items() if abs(x)>EPS}
    raw=[];hard=[];over=None;bonfires=scare=0
    # Player counters are absolute per-loop totals. They can break ties on
    # repeated inputs but must not override contradictory tile evidence.
    fields=('Body','Spirit','Heart','FirefliesInteracted')
    observed=tuple(player.get(x) for x in fields)
    use_counts=all(x is not None for x in observed) and any(player.get(x)!=old_player.get(x) for x in fields)
    tally=[0,0,0,0];preferred=[]
    burns=None
    if 'RodentAffinity' in b and 'RodentAffinity' in a:
        n=sum(gains.get(k,0)/value for k,value in [('RodentAffinity',55),('CritterAffinity',75),('VillagerAffinity',115)])
        if abs(round(n)-n)<EPS and n>0:burns=round(n)
    trained=gains.get('HandToHand',0)/25 or None
    if not bad:
        raw.append(0)
        if not burns and not trained:hard.append(0)
    for i,(p,k,t,end,skip) in enumerate(trace,1):
        if use_counts:
            if p in ALTARS and t!='C':tally['TER'.index(t)]+=1
            elif k=='E' and p in FLIES:tally[3]+=1
        if t=='E':
            bonfires+=int(p in BONFIRES);scare+=int(p in SC)
        key=(p,t)
        if not skip:
            lo,hi=ranges.get(key,(0,0));n=counts[key]+1
            factor=3 if n==1 else 1
            x=d[key];tt=None
            if t=='R':
                if layer.get(key)=='Element' and spoken.get(p,0)>0:tt=spoken[p]
                lower=_lv(origin[key]+lo)//10
                upper=_lv(origin[key]+hi)//10
                lo+=14*factor/(1+upper/3)
                hi+=26*factor/(1+lower/3)
            else:
                lo+=14*factor;hi+=26*factor
            ranges[key]=(lo,hi);counts[key]=n
            if _fits(lo,hi,n,x,t,tt):bad.discard(key)
            else:bad.add(key)
            if over is None and (lo>x+EPS or (tt is not None and n>tt)):over=i-1
        if not bad:
            raw.append(i)
            if (burns is None or bonfires==burns) and (trained is None or scare==trained):
                hard.append(i)
                if use_counts and tuple(tally)==observed:preferred.append(i)
    warn=[]
    if loops is not None and loops not in (0,1):warn.append('not a single loop')
    if raw and not hard:warn.append('skill gains disagree with tile counts')
    candidates=(preferred or hard) if not warn else []
    if confirmed:
        candidates=[i for i in candidates if i>=max(confirmed)]
        if not candidates:warn.append('ending flag disagrees with tile counts')
    matched=max(candidates) if candidates else (over if over is not None else len(trace))
    exact=len(candidates)==1
    status='mismatch' if not candidates else 'ambiguous' if not exact else 'complete' if matched==len(text) else 'partial'
    def step(i):
        if i<0 or i>=len(trace):return None
        p,k,t,end,skip=trace[i]
        lo,hi=ranges.get((p,t),(0,0))
        return dict(step=i+1,key=k,pos=list(p),action=WORDS[t],to=list(end),field=F[t],
                    tile=NAMES.get(p,'fireflies' if p in FLIES else None),observed_xp=_num(d[p,t]),
                    planned_tile_xp=[_num(lo),_num(hi)],no_xp=skip)
    def diff(p,t):
        lo,hi=ranges.get((p,t),(0,0))
        return dict(pos=list(p),field=F[t],action=WORDS[t],layer=layer.get((p,t)),
                    planned=counts[p,t],expected_xp=[_num(lo),_num(hi)],observed_xp=_num(d[p,t]))
    totals=Counter()
    for (p,t),x in d.items():totals[F[t]]+=x
    differences=[diff(p,t) for p,t in sorted(bad)]
    position=trace[matched-1][3] if matched else (61,51)
    result=dict(status=status,exact=exact,total=len(text),matched=matched,
        possible=[min(candidates),max(candidates)] if candidates else None,
        candidate_count=len(candidates),loop_delta=loops,position=list(position),
        last=step(matched-1),next=step(matched),missing=len(text)-matched,
        missing_head=text[matched:matched+24],gains=gains,
        tile_xp={k:_num(x) for k,x in totals.items()},
        differences=differences[:8],difference_count=len(differences))
    if warn:result['warnings']=warn
    if preferred and len(preferred)<len(hard):result['counter_tiebreak']=True
    if flags:result['new_flags']=flags
    if status=='ambiguous':
        result['first_uncertain']=step(min(candidates))
        if len(candidates)<=12:result['candidates']=candidates
    if status=='mismatch':result['unverified_prefix']=True
    return result
