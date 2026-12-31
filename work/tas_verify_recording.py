"""Inspect a finished local recording and its event timing. Does not control the game."""
from pathlib import Path
import json,re,sys,subprocess as sp
import numpy as np
from recorder.capture import RUNS,FF
def verify(tag,video=None):
    d=RUNS/tag
    j=lambda x:json.loads((d/x).read_text(encoding='utf8'))
    result=j('tas-result.json')
    assert result['success'] and result['game_closed']
    sync=j('sync.json');ready=j('ready.json')
    events=[json.loads(l) for l in (d/'tas.jsonl').read_text(encoding='utf8').splitlines()]
    def pick(kind):return [e for e in events if e['event']==kind]
    def only(kind):
        match=pick(kind);assert len(match)==1,kind
        return match[0]
    assert ready['pid']==only('launched')['pid']==only('close_game')['pid']
    if result.get('virtual_display'):
        info=only('virtual_display')
        assert info['virtual'] and info['rect']==result['virtual_display']['rect']
        assert info['rect'][2:]==[2560,1440]
        assert any(e['game']==info['rect']==e['target'] for e in pick('display'))
        assert info['qpc_ns']<only('start')['qpc_ns']
    assert 'PROCESS_LOOPBACK_ACTIVE pid='+str(ready['pid']) in (d/'audio.log').read_text()
    assert sync['audio_above_floor'] and sync['video_fps']==60 and sync['video_width']==2560 and sync['video_height']==1440
    assert only('record_ready')['qpc_ns']<only('start')['qpc_ns']
    rehearsal=result['mode'] in ('demo','three','first')
    if rehearsal:
        assert result['restored']
        finish=only('test_end')
        assert finish['loops']==len(pick('result')) and len(pick('play'))==1+finish['loops']
        if result['mode'] in ('three','first'):
            assert finish['through']==result['mode']
            phases=[int(e['phase']) for e in pick('phase') if str(e['phase']).isdigit()]
            assert set(phases)=={1,3} and len(phases)==finish['loops']
            assert int(finish['next_phase']) not in ((1,3) if result['mode']=='three' else (3,))
    else:
        finish=only('finish')
        assert finish['panel']['settled'] and not pick('test_end')
    assert only('close_game')['qpc_ns']>finish['qpc_ns']
    parked=0;pressed=set();mouse=False
    for q,e in enumerate(events):
        kind=e['event']
        if kind=='mouse':
            assert mouse!=e['down']
            mouse=e['down']
            if not mouse:
                near=events[q+1]
                assert near['event']=='move' and near.get('park') and (near['x'],near['y'])==(1279,719)
                parked+=1
        if kind=='key':
            k=e['key']
            if e['down']:
                assert k not in pressed
                pressed.add(k)
            else:pressed.remove(k)
    assert not mouse and not pressed
    for q in pick('move'):
        if q.get('park') and q['qpc_ns']>only('start')['qpc_ns']:
            x,y=q.get('origin',(0,0))
            assert q['physical'] in ([x+2559,y+1439],[x+2558,y+1438]),'Cursor is outside lower right corner'
    result_path=Path(video or result['video'])
    # Decode both delivered streams. Check the first seconds of audio and late samples.
    def sample(s):
        audio=sp.check_output([FF,'-loglevel','error','-nostdin','-ss',str(s),'-i',str(result_path),'-map','0:a:0','-t','5','-f','s16le','-'],creationflags=sp.CREATE_NO_WINDOW)
        return int(np.max(np.abs(np.frombuffer(audio,dtype='<i2').astype('int32'))))
    streams=(d/'export-check.txt').read_text(errors='replace')
    assert all(term in streams for term in ('3072x1440','60 fps','48000 Hz','stereo'))
    actual=sync['duration_sec']
    peak=[sample(t) for t in (2,actual/2,actual-8)]
    assert min(peak)>3
    assert abs((sync['audio_summary']['frames']+sync['audio_delay_samples'])/48000-actual)<3
    before=only('start')['qpc_ns']
    zero=sync['video_zero_qpc_ns']
    assert 0<before-zero<60e9 and (finish['qpc_ns']-zero)/1e9<actual
    stats=dict(mode=result['mode'],pid=ready['pid'],seconds=actual,frames=sync['video_frames'],audio_peaks=peak,clicks_parked=parked,
      menu_to_start_sec=round((before-zero)/1e9,3),timer_end_sec=round((finish['qpc_ns']-before)/1e9,3),
      loops=len(pick('result')),clicks=len(pick('mouse'))//2,reuses=len(pick('reuse')),
      forecast_checks=pick('preview_check'),finalized=True,restored=result.get('restored',False))
    if result.get('virtual_display'):
        stats.update(virtual_display=result['virtual_display'],position_changes=len(pick('resize_recovered')))
    if result_path.name.endswith('-LiveSplit.mp4'):
        from recorder import ls_splits
        import xml.etree.ElementTree as et
        data=ls_splits.build(d)
        raw=result_path.with_name(tag+'-game.mkv')
        assert raw.exists() and raw.stat().st_size==(d/'capture.mkv').stat().st_size
        xml=result_path.with_name(tag+'.lss').read_bytes()
        root=et.fromstring(ls_splits.canonical(xml))
        nodes=root.findall('Segments/Segment')
        assert [s.findtext('Name') for s in nodes]==data['names']
        assert [s.findtext('SplitTimes/SplitTime/RealTime') for s in nodes]==[
            ls_splits.as_time(t-before) for t in data['times']]
        assert data['times'][-1]==finish['qpc_ns']
        assert (data['mode']=='test_end')==rehearsal
        if result['mode'] in ('three','first'):assert data['names']==['Tutorial','Rat Hunt','Scarecrow']
        assert result_path.with_name(tag+'-splits.csv').is_file()
        stats.update(livesplit=True,segments=len(nodes),real_time=ls_splits.as_time(data['times'][-1]-before))
    (d/('verification-livesplit.json' if video else 'verification.json')).write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats,indent=2))
if __name__=='__main__':verify(sys.argv[1])
