"""Keep v0 protected. The v0.1 patch changes only the route across the forest."""
from pathlib import Path
import json,hashlib
V=Path(__file__).resolve().parents[1]/'outputs'/'Ending3-v0'
V1=V.parent/'Ending3-v0.1'
def corrected(pl):
    assert pl['loop']==733
    keys=pl['keys']
    assert len(keys)==25940 and keys[25155:25178]=='AAWAAAWAAAAAASSAASSSAAS'
    new=keys[:25155]+'SSSSSAAS'+'A'*13+'WW'+keys[25178:]
    assert len(new)==len(keys)
    return dict(pl,keys=new,variant='26v001-south')
def export():
    plans=[json.loads(s) for s in (V/'seed124.jsonl').read_text().splitlines()]
    before=plans[-1]
    after=corrected(before)
    plans[-1]=after
    V1.mkdir(exist_ok=True)
    def write(name,text):
        f=V1/name
        if f.exists():assert f.read_bytes()==text.encode()
        else:f.write_bytes(text.encode())
    write('seed124.jsonl',''.join(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n' for p in plans))
    write('733.txt',after['keys']+'\n')
    record=dict(base='v0',loop=733,changed_one_based_inclusive=[25156,25178],start=[67,48],end=[52,52],old=before['keys'][25155:25178],new=after['keys'][25155:25178],sha256=hashlib.sha256(after['keys'].encode()).hexdigest())
    write('change.json',json.dumps(record,indent=2)+'\n')
    print(record)
if __name__=='__main__':export()
