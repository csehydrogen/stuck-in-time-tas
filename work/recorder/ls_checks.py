"""Offline tests. Live game, UI, and real save files are never touched."""
import json,os,shutil,tempfile,sys
from unittest.mock import patch
from pathlib import Path
from xml.etree import ElementTree as et
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from recorder import ls_render as v, ls_splits as s,recompose
import tas_standalone as t
from tas_play import Runner
def check_splits(d):
    records=[]
    def add(event,ts,**rest):records.append(dict(event=event,qpc_ns=ts,**rest))
    start=4_257_334_500
    add('start',start)
    ts=start+62_492_017_000
    add('clean_tutorial',ts)
    # Minimal synthetic run covering each split reached by the recorded route.
    phases=[1,3,1,3,4,2,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,26]
    for i,phase in enumerate(phases,1):
        q=dict(phase=phase,loop=i,kind='Finish' if phase==26 else 'Training')
        add('phase',ts+10000000,phase=str(q['phase']),loop=q['loop'])
        if q['kind']=='Finish':
            ts+=2300*s.NS
            add('play',ts)
            ts+=1670*s.NS+899299900
            add('pending_end',ts)
            add('stats',ts+12*s.NS,loop=733)
            add('finish',ts,verified_ns=ts+21*s.NS)
        else:
            ts+=48*s.NS+3300
            add('result',ts,loop=q['loop'])
    def write(events):
        (d/'tas.jsonl').write_text('\n'.join(map(json.dumps,events)))
        (d/'sync.json').write_text('{"video_zero_qpc_ns":0}')
    write(records)
    data,states=v.prepare(d)
    assert len(data['names'])==19 and data['names'][-2:]==['Final Input','Ending 3']
    assert len(data['times'])==19 and data['times'][-1]==ts
    assert len(set(data['names']))==len(data['names'])
    archived=s.canonical((d/'run.lss').read_bytes())
    nodes=et.fromstring(archived).findall('Segments/Segment')
    assert [x.findtext('SplitTimes/SplitTime/RealTime') for x in nodes]==[s.as_time(n-start) for n in data['times']]
    frames=[int(ts*60/s.NS)+k for k in [-1,1,600]]
    imgs=[b''.join(x) for x in v.generate(data,states,0,s.iter_events(d),frames)]
    assert len(imgs[0])==512*1440*3 and imgs[0]!=imgs[1] and imgs[1]==imgs[2]
    write(records[:-1]+[dict(event='interrupted',qpc_ns=ts+21*s.NS)])
    stopped,_=v.prepare(d)
    assert stopped['mode']=='interrupted' and 'Personal Best"><RealTime>' not in (d/'run.lss').read_text()
    print('19 splits, corrected ending timestamp, clock freeze and interruption passed.')

def check_flow(d,mode):
    d.mkdir()
    game=d/'game.save'
    game.write_bytes(b'original')
    second=d/'previous.save'
    fake=[]
    def session(mode,tag,loops):
        target=d/tag
        target.mkdir()
        fake.append(mode)
        if mode=='prepare':
            game.unlink()
        else:
            game.write_bytes(b'new game state')
            second.write_bytes(b'previous game state')
        t.write_json(target/'tas-result.json',dict(muxed=True,errors=[],success=False))
        return True
    with patch.object(t,'DEFAULT',game),patch.object(t,'FILES',[game,second]),patch.object(t.cap,'RUNS',d),\
         patch.object(t.game,'running',return_value=False),patch.object(t,'guard'),patch.object(t,'check_capacity'),\
         patch.object(t,'session_run',side_effect=session),patch.object(t,'publish_raw',return_value='fake.mkv'),\
         patch.object(t,'export',return_value='fake.mp4'),patch.object(t.time,'sleep'):
        assert t.execute(mode,'offline',6)
    assert fake==['prepare',mode]
    assert game.read_bytes()==(b'original' if mode in t.TESTS else b'new game state')
    assert second.exists()==(mode=='run')
    assert not list(d.glob('*/*.save')) and not list(d.glob('**/pre-run')) and not Runner.archive_exact
    print('Offline',mode,'save handling passed.')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        check_splits(path)
        check_flow(path/'main','run')
        check_flow(path/'test','demo')
