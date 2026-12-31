"""Offline route diagnostics for the Caporal's separately saved fight levels.

Read-only. Supply two parsed snapshots, byte strings or explicit archive paths.
The four fights at (58,31) train distinct Xtra.FightingFamiliarityLvl fields.
Reconcile these independently, leaving all other evidence to v0compare.
"""
import json
from pathlib import Path
import v0compare as v


CAPORAL=(58,31)
GATE=(54,50)


def _caporal(row):
    extra=row.get('Xtra')
    if not isinstance(extra,dict):
        extra={}
    return [extra.get('FightingFamiliarityLvl'+str(i),0) for i in range(1,5)]


def compare(before,after,keys=None):
    old,new=v._read(before),v._read(after)
    text=v._keys(old['ActionListData'] if keys is None else keys)
    b,a=v._grid(old),v._grid(new)
    def levels(grid):
        return _caporal(grid['ElementData'].get(CAPORAL,{}))
    gains=[n-o for o,n in zip(levels(b),levels(a))]
    if not any(gains):
        return v.compare(old,new,text)
    d,origin,layer,tt=v._delta(b,a)
    trace=list(v._trace(text,origin,d,old.get('SkillsData',{}).get('Skills',{})))
    fought=[i for i,(p,k,t,end,skip) in enumerate(trace) if p==CAPORAL and k=='T']
    count=sum(x>0 for x in gains)
    # Only reconcile a contiguous sequence of independently valid first gains.
    if (len(fought)<count or not count or any(gains[count:]) or d[CAPORAL,'T']
            or any(not v._fits(42,78,1,x,'T',None) for x in gains[:count])):
        result=v.compare(old,new,text)
        result.setdefault('warnings',[]).append('unexpected Caporal Xtra evidence')
        result.update(status='mismatch',exact=False,unverified_prefix=True,caporal_xp=gains)
        return result
    skip=set(fought[:count])
    indices=[i for i in range(len(text)) if i not in skip]
    generic=''.join(text[i] for i in indices)
    result=v.compare(old,new,generic)
    # A supported prefix includes all verified fights. Convert the index of
    # the first uncompleted key back into the unmodified input stream.
    indices.append(len(text))
    def restore(step):
        if step is not None:
            step['step']=indices[step['step']-1]+1
        return step
    matched=indices[result['matched']]
    if result.get('possible'):
        result['possible']=[indices[i] for i in result['possible']]
    if result.get('candidates'):
        result['candidates']=[indices[i] for i in result['candidates']]
    for k in ('next','last','first_uncertain'):
        restore(result.get(k))
    if matched-1 in skip:
        result['last']=dict(step=matched,key='T',pos=list(CAPORAL),action='fight',
                            to=list(CAPORAL),tile='Caporal',observed_xp=gains[count-1],
                            field='Xtra.FightingFamiliarityLvl'+str(count))
    if matched<=max(skip):
        result.setdefault('warnings',[]).append('other evidence ends before confirmed Caporal fight')
        result.update(status='mismatch',exact=False,unverified_prefix=True)
    result.update(total=len(text),matched=matched,missing=len(text)-matched,
                  missing_head=text[matched:matched+24],caporal_xp=gains,
                  caporal_steps=[i+1 for i in fought[:count]])
    if result.get('next') and result['next']['pos']==list(GATE):
        result['next']['tile']='Old Man Gate'
    return result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path,help='completed evidence folder with entered.save and after.save')
    folder=parser.parse_args().archive
    print(json.dumps(compare(folder/'entered.save',folder/'after.save'),ensure_ascii=False))
