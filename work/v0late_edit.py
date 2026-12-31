"""Offline diff for raw saved action groups. Never opens saves or sends input."""
import re
from pilotcheck import route
from tas_io import changes

def plan_chunk(snapshot, target, cap=400):
    """Return (steps, expected expanded text) for one Game.enter and resnapshot.

    One BACK removes one stored group. A run of 300 repeated keys may occupy
    either one group or three groups of 100, depending on the list editor.
    No assumption about this boundary is needed when appending at the tail.
    """
    if cap < 1 or not re.fullmatch(r'[WASDTER]{1,150000}',target):
        raise ValueError('Bad target or chunk size')
    action_list=snapshot['ActionListData']
    text,_,unknown=route(action_list)
    if unknown or len(text)>150000:
        raise ValueError('Bad source')
    offset=retained=0
    for entry in action_list:
        count=int(entry['RepeatNumber'])
        if not count:raise ValueError('Empty group')
        if text[offset:offset+count]!=target[offset:offset+count]:break
        offset+=count
        retained+=1
    erase=len(action_list)-retained
    if erase>=cap:
        keep=len(text)-sum(int(entry['RepeatNumber']) for entry in action_list[-cap:])
        return [('BACK',False)]*cap,text[:keep]
    steps=[('BACK',False)]*erase
    if offset<len(target):
        for k,shift in changes('',target[offset:])[:cap-erase]:
            steps.append((k,shift))
            offset+=10 if shift else 1
    return steps,target[:offset]

if __name__=='__main__':
    from pilotcheck import KEYS
    from v0late_chunks import rows,groups
    keynames={k:'o_AL_'+n for n,k in KEYS.items()}
    def run(old,new,size):
        arr=[dict(Type=keynames[g[0]],RepeatNumber=min(size,len(g)-i)) for g in groups(old) for i in range(0,len(g),size)]
        for _ in range(250):
            steps,expected=plan_chunk({'ActionListData':arr},new)
            for k,ten in steps:
                if k=='BACK':arr.pop()
                else:
                    n=10 if ten else 1
                    if arr and arr[-1]['Type']==keynames[k] and arr[-1]['RepeatNumber']+n<=size:
                        arr[-1]['RepeatNumber']+=n
                    else:arr.append(dict(Type=keynames[k],RepeatNumber=n))
            actual,_,unknown=route(arr)
            assert actual==expected and not unknown
            if actual==new:return
        raise AssertionError('limit')
    for size in (100,999,5000):
        old=''
        for item in rows:
            run(old,item['keys'],size);old=item['keys']
        run(old,rows[-2]['keys'],size)
        run(old[:10545]+'A'+old[10545:],old,size)
        run(old[:20000]+'S'+old[20001:],old,size)
        print('simulated group size',size,'ok')
