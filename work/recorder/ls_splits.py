"""Post-run splits for the elapsed real-time clock. No interaction with the game.
Use LiveSplit Core to drive the layout and export a standard RealTime LSS file.
No planner predictions or reference run are used as split times.
"""
import ctypes as c
import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from functools import lru_cache
if __package__:
    from .sidebar import iter_events
else:
    from sidebar import iter_events

DLL=Path(__file__).resolve().parents[1]/'recordlab_deps'/'livesplit'/'livesplit_core.dll'
NS=1_000_000_000
MAIN='Ending 3 (TAS)'
STAGES=['Rat Hunt','Scarecrow','Forest Training','Eat Them','The Elder','Password',
        'Mine','Sewers','Mana Kill','Return Passage','Town','Defense Training',
        'Ghost Vision','Chancellor’s Ghost','Castle Approach','Assassin','Altar','Final Input']
INDEX={1:0,3:1,4:2,2:3,5:4,6:5,7:6,8:6,9:7,10:8,11:8,12:8,13:8,14:9,15:10,
       16:11,17:11,18:11,19:12,20:13,21:14,22:14,23:15,24:16,25:16,26:17}
@lru_cache(maxsize=1)
def core():
    # Only the public ABI of the official portable Windows x64 distribution.
    dll=c.CDLL(str(DLL))
    P=c.c_void_p
    S=c.c_char_p
    def bind(name,result,*args):
        fn=getattr(dll,name)
        fn.argtypes=args
        fn.restype=result
    bind('Run_new',P)
    bind('Run_push_segment',None,P,P)
    bind('Segment_new',P,S)
    for key in ('game_name','category_name'):bind('Run_set_'+key,None,P,S)
    bind('Run_parse',P,S,c.c_size_t,S)
    bind('ParseRunResult_parsed_successfully',c.c_bool,P)
    bind('ParseRunResult_unwrap',P,P)
    bind('Run_save_as_lss',S,P)
    bind('Run_len',c.c_size_t,P)
    bind('Timer_new',P,P)
    bind('Timer_start',None,P)
    bind('Timer_set_current_timing_method',None,P,c.c_uint8)
    bind('Timer_initialize_game_time',None,P)
    bind('Timer_pause_game_time',None,P)
    bind('Timer_set_game_time',None,P,P)
    bind('Timer_split',None,P)
    bind('TimeSpan_from_seconds',P,c.c_double)
    bind('Layout_default_layout',P)
    bind('Layout_settings_as_json',S,P)
    bind('Layout_parse_json',P,S)
    bind('Layout_state_as_json',S,P,P)
    for obj in ('Layout','Timer','Run','ParseRunResult','TimeSpan'):bind(obj+'_drop',None,P)
    return dll

def build(d):
    marks=[e for e in iter_events(d) if e['event'] in {'phase','start','clean_tutorial','result','play','finish','test_end','interrupted','error'}]
    start=next((e['qpc_ns'] for e in marks if e['event']=='start'),None)
    stop=next((e for e in marks if e['event'] in ('finish','test_end','interrupted','error')),None)
    end=stop['qpc_ns'] if stop else None
    mode=stop['event'] if stop else 'incomplete'
    test=mode=='test_end'
    category=f"{stop['loops']} Loops (TAS Test)" if test else MAIN
    if (d/'continuation.json').is_file() or ((d/'sync.json').is_file() and
            json.loads((d/'sync.json').read_text(encoding='utf-8-sig')).get('resumed')):
        category='Ending 3 (TAS, resumed)'
    names=['Tutorial']
    times=[]
    def add(ts,name=None):
        if start is None or ts<=start or (times and ts<=times[-1]) or len(times)>=len(names):
            raise ValueError('Invalid split boundary')
        times.append(ts)
        if name:names.append(name)
    if test and stop.get('through') in ('three','first'):
        category='First Scarecrow Block (TAS Test)' if stop['through']=='first' else 'Through Scarecrow (TAS Test)'
        intro=next(e['qpc_ns'] for e in marks if e['event']=='clean_tutorial')
        add(intro,'Rat Hunt')
        first=next(e['qpc_ns'] for e in marks if e['event']=='phase' and str(e['phase']).lstrip('0')=='3')
        last_rat=max(e['qpc_ns'] for e in marks if e['event']=='result' and e['qpc_ns']<first)
        add(last_rat,'Scarecrow')
        add(end)
    elif test:
        # In the rehearsal the single training phase would fill the whole video.
        # Each completed loop is a split, and has its own test category.
        intro=next(e for e in marks if e['event']=='clean_tutorial')
        add(intro['qpc_ns'],'Rat Hunt 1')
        for e in marks:
            if e['event']=='result' and e['loop']<stop['loops']:
                add(e['qpc_ns'],'Rat Hunt '+str(e['loop']+1))
        add(end)
    else:
        high=-1
        boundary=None
        final_go=False
        for e in marks:
            ts=e['qpc_ns']
            if start is None or ts<start or (end is not None and ts>=end):continue
            kind=e['event']
            if kind in ('clean_tutorial','result'):
                boundary=ts
            if kind=='phase' and str(e['phase']).isdigit():
                idx=INDEX.get(int(e['phase']),-1)
                if idx>high:
                    # Once a new area is reached, brief returns to earlier
                    # training belong to that stage. Skipped stages stay absent.
                    add(boundary or ts,STAGES[idx])
                    high=idx
                boundary=None
            if kind=='play' and high==INDEX[26] and not final_go:
                add(ts,'Ending 3')
                final_go=True
        if mode=='finish':
            if not final_go:raise ValueError('No final GO in a completed run')
            add(end)
        else:
            category='Interrupted (TAS)'
    return dict(category=category,start=start,end=end,mode=mode,names=names,times=times)

def run(data):
    b=core()
    r=b.Run_new()
    b.Run_set_game_name(r,b'Stuck in Time')
    b.Run_set_category_name(r,data['category'].encode())
    for name in data['names']:
        b.Run_push_segment(r,b.Segment_new(name.encode()))
    return r

def as_time(ns):
    whole,nano=divmod(ns,NS)
    return f'{whole//3600:02d}:{whole//60%60:02d}:{whole%60:02d}.{nano:09d}'

def canonical(xml):
    b=core()
    result=b.Run_parse(xml,len(xml),None)
    if not b.ParseRunResult_parsed_successfully(result):
        b.ParseRunResult_drop(result)
        raise ValueError('LiveSplit could not load the exported run')
    parsed=b.ParseRunResult_unwrap(result)
    try:return b.Run_save_as_lss(parsed)
    finally:b.Run_drop(parsed)

def write_files(d,data):
    b=core()
    r=run(data)
    try:root=ET.fromstring(b.Run_save_as_lss(r))
    finally:b.Run_drop(r)
    # Only a completed run can become a PB. Rehearsals have a separate category.
    if data['mode'] in ('finish','test_end'):
        assert len(data['times'])==len(data['names']) and data['times'][-1]==data['end']
        root.find('AttemptCount').text='1'
        attempt=ET.SubElement(root.find('AttemptHistory'),'Attempt',id='1')
        ET.SubElement(attempt,'RealTime').text=as_time(data['end']-data['start'])
        prev=data['start']
        for node,ts in zip(root.find('Segments'),data['times']):
            ET.SubElement(node.find('SplitTimes/SplitTime'),'RealTime').text=as_time(ts-data['start'])
            elapsed=as_time(ts-prev)
            ET.SubElement(node.find('BestSegmentTime'),'RealTime').text=elapsed
            hist=ET.SubElement(node.find('SegmentHistory'),'Time',id='1')
            ET.SubElement(hist,'RealTime').text=elapsed
            prev=ts
    xml=canonical(ET.tostring(root,encoding='utf-8',xml_declaration=True))
    assert [n.text for n in ET.fromstring(xml).findall('Segments/Segment/Name')]==data['names']
    (d/'run.lss').write_bytes(xml)
    zero=json.loads((d/'sync.json').read_text(encoding='utf-8-sig'))['video_zero_qpc_ns']
    with (d/'splits.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['Segment','Segment time','Real time','Video time'])
        prev=data['start']
        for name,ts in zip(data['names'],data['times']):
            w.writerow([name,as_time(ts-prev)[:-6],as_time(ts-data['start'])[:-6],as_time(ts-zero)[:-6]])
            prev=ts

def layouts(data):
    """Replay QPC timestamps on Core's controllable clock for offline rendering.
    Only RealTime is written to the splits file. No game clock or speed multiplier.
    """
    b=core()
    t=b.Timer_new(run(data))
    default=b.Layout_default_layout()
    settings=json.loads(b.Layout_settings_as_json(default))
    b.Layout_drop(default)
    title,splits,timer=settings['components'][:3]
    title['Title']['show_attempt_count']=False
    s=splits['Splits']
    s.update(visual_split_count=16,split_preview_count=4,fill_with_blank_space=False,
             split_time_accuracy='Hundredths',show_column_labels=False)
    s['columns']=s['columns'][:1]
    if len(data['names'])<=9:
        s['columns'].append(dict(s['columns'][0],name='Segment',start_with='Empty',update_with='SegmentTime'))
    timer['Timer']['accuracy']='Milliseconds'
    settings['components']=[title,splits,timer]
    l=b.Layout_parse_json(json.dumps(settings).encode())
    if not l:raise ValueError('Invalid split layout')
    def state():return json.loads(b.Layout_state_as_json(l,t))
    try:
        b.Timer_set_current_timing_method(t,1)
        result=[state()]
        b.Timer_start(t)
        b.Timer_initialize_game_time(t)
        b.Timer_pause_game_time(t)
        result.append(state())
        for ts in data['times']:
            span=b.TimeSpan_from_seconds((ts-data['start'])/NS)
            b.Timer_set_game_time(t,span)
            b.TimeSpan_drop(span)
            b.Timer_split(t)
            result.append(state())
        return result
    finally:
        b.Layout_drop(l)
        b.Timer_drop(t)

if __name__=='__main__':
    import sys
    d=Path(sys.argv[1])
    data=build(d)
    write_files(d,data)
    print(data,layouts(data)[-1]['components'][-1])
