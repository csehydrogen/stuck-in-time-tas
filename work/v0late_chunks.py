import json,re,sys,collections,pathlib,os,math,gzip
from tas_io import active,changes,apply_fake
trial=pathlib.Path(__file__).resolve().parents[1]/'outputs/Ending3-wg0.jsonl'
rows=([json.loads(row) for row in trial.read_text(encoding='utf8').splitlines()] if trial.is_file() else
      [dict(keys=k) for k in ['WDTTAAE','W'*280+'S'*35+'R'*503, 'W'*275+'D'*90+'T'*23832+'E']])
groups=lambda text:[match.group(0) for match in re.finditer(r'(.)\1*',text)]
def check(old,new,cap=None):
 sizes=[]; groupsdata=groups(old)
 for i in range(1025):
    steps=changes(old,new)[:400]
    if not steps:return sizes
    expected=apply_fake(old,steps)
    for k,ten in steps:
        if k=='BACK':
            if groupsdata:groupsdata.pop()
        else:
            count=10 if ten else 1
            if groupsdata and groupsdata[-1][0]==k and (not cap or len(groupsdata[-1])+count<=cap):groupsdata[-1]+=k*count
            else:groupsdata.append(k*count)
    old=''.join(groupsdata)
    if old!=expected:raise ValueError(i,len(old),len(expected))
    sizes.append((len(steps),len(groupsdata),len(old)))
 raise ValueError("limit")
if __name__=='__main__':
 for cap in [None,100,999]:
    for i,row in enumerate(rows):
        try: chunks=check(rows[i-1]['keys'] if i else '',row['keys'],cap)
        except ValueError as e:
            print('mismatch',cap,i+1,e)
            break
    else:print('ok',cap,chunks)
 print('fresh final',check('',rows[-1]['keys']))
