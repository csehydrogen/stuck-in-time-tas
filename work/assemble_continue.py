"""Join game-only recordings of a continued TAS. No gameplay or save access."""
from pathlib import Path
from PIL import Image, ImageDraw
import argparse,json,re,subprocess as sp,math,os,time,ctypes as c
import xml.etree.ElementTree as ET
import numpy as np
from recorder import sidebar as sb, ls_splits as ls
from recorder.continued_timeline import build_timeline
from tas_standalone import publish,export,publish_raw,write_json,OUTPUT
FF=sb.FF
RUNS=sb.RUNS

def clock(n):
    t=round(n*1000)
    m,ms=divmod(t,1000)
    m,s=divmod(m,60)
    h,m=divmod(m,60)
    return f'{h}:{m:02}:{s:02}.{ms:03}'

def cover(t,duration,measured=None):
    im=Image.new('RGB',(2560,1440),'#0d1017')
    draw=ImageDraw.Draw(im)
    white='#f3f5fa'
    blue='#82afff'
    muted='#b7c2d6'
    def label(x,y,s,size,color=white,face=sb.MED,anchor='lm'):
        draw.text((x,y),s,font=sb.font(size,face),fill=color,anchor=anchor)
    draw.line((274,244,2286,244),'#384051',3)
    draw.line((274,244,556,244),blue,7)
    label(274,179,'STUCK IN TIME     /     ENDING 3',38,white,sb.BOLD)
    label(2286,179,'RESUMED TAS',38,blue,sb.BOLD,'rm')
    label(268,436,'Recording interrupted',112,white,sb.BOLD)
    label(274,597,'The game closed while the TAS was entering the final route.',50,muted,sb.SANS)
    label(274,680,'Play resumes from the same save. The timer includes this gap.',50,muted,sb.SANS)
    label(274,956,'TIME UNTIL RECORDING RESUMES',36,blue,sb.BOLD)
    left=max(0,math.ceil(duration-t))
    label(2286,944,f'{left//60:02}:{left%60:02}',108,white,sb.MONO,'rm')
    draw.rounded_rectangle((274,1058,2286,1074),8,fill='#2d394d')
    if t>0:draw.rounded_rectangle((274,1058,274+round(2012*t/duration),1074),8,fill=blue)
    label(274,1165,'Recording gap',39,muted)
    label(2286,1165,clock(measured if measured is not None else duration),49,white,sb.MONO,'rm')
    return im

def run(args,log):
    with log.open('wb') as f:
        sp.run([FF,'-nostdin','-hide_banner',*args],cwd=log.parent,stdout=f,stderr=f,check=True,creationflags=sp.CREATE_NO_WINDOW)

def probe_frames(d,src,frames,logname):
    # Validate with a packet count without decoding many hours of H.264.
    log=d/(logname+'.txt')
    run(['-loglevel','error','-progress','pipe:1','-i',str(src),'-map','0:v:0','-c','copy','-f','null','-'],log)
    result=int(re.findall(r'(?m)^frame=(\d+)',log.read_text())[-1])
    if result!=frames:raise ValueError((src,frames,result))

def gap_video(d,detail,index):
    n=detail['frames']
    target=d/('gap%d.mkv'%index)
    if target.is_file():return target
    duration=n/60
    tmp=d/('gap%d.partial.mkv'%index)
    # Only the intermission card is generated. Silence occupies the exact
    # number of 48 kHz samples between the original recordings.
    cmd=[FF,'-nostdin','-hide_banner','-y','-f','rawvideo','-pixel_format','rgb24',
         '-video_size','2560x1440','-framerate','1','-i','pipe:0','-f','lavfi','-i',
         'anullsrc=r=48000:cl=stereo','-map','0:v:0','-map','1:a:0',
         '-vf',f'fps=60,trim=end_frame={n},scale=out_color_matrix=bt601:out_range=tv,format=yuv420p,setsar=1',
         '-af',f'atrim=end_sample={n*800}','-c:v','h264_nvenc','-profile:v','high','-preset','p4',
         '-rc','vbr','-cq','17','-b:v','3600k','-maxrate','5200k','-bufsize','20800k',
         '-colorspace','smpte170m','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
         '-g','120','-fps_mode','cfr','-r','60','-c:a','flac',str(tmp)]
    with (d/('gap%d.log'%index)).open('wb') as log:
        with sp.Popen(cmd,cwd=d,stdin=sp.PIPE,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW) as proc:
            with proc.stdin as feed:
                for i in range(math.ceil(duration)):
                    feed.write(cover(i,duration,detail['measured_gap_ns']/ls.NS).tobytes())
            if proc.wait():raise RuntimeError('Gap card encode failed')
    probe_frames(d,tmp,n,'gap%d-count'%index)
    tmp.rename(target)
    return target

def combine(d,parts,meta):
    target=d/'capture.mkv'
    if target.is_file():return
    sources=[]
    for k,p in enumerate(parts):
        if k and meta['gaps'][k-1]:
            sources.append((gap_video(d,meta['gap_details'][k-1],k),meta['gaps'][k-1]))
        sources.append((p/'capture.mkv',meta['frames'][k]))
    lines=['ffconcat version 1.0']
    for src,n in sources:
        path=src.resolve(strict=True).as_posix()
        if "'" in path or not src.resolve().is_relative_to(RUNS.resolve()):raise ValueError('Unknown input')
        lines.extend(["file '"+path+"'",f'duration {n/60:.9f}'])
    (d/'sources.ffconcat').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print('Joining original footage with timed gap',flush=True)
    # FLAC stream headers can have different block sizes. Use the same alignment
    # as capture.mux on the source PCM and encode a single lossless stream.
    inputs=[]
    af=[]
    for k,p in enumerate(parts):
        offset=json.loads((p/'sync.json').read_text())['audio_delay_samples']
        length=meta['frames'][k]*800
        gap=meta['gaps'][k]*800 if k<len(meta['gaps']) else 0
        audio=p/'audio.s16'
        if audio.stat().st_size//4+offset<=0:raise ValueError('No valid audio')
        inputs.extend(['-f','s16le','-ar','48000','-ac','2','-i',str(audio)])
        adjust=f'adelay={offset}S:all=1' if offset>=0 else f'atrim=start_sample={-offset}'
        af.append(f'[{k+1}:a:0]{adjust},atrim=end_sample={length},apad=whole_len={length+gap},asetpts=N/SR/TB[a{k}]')
    af.append(''.join(f'[a{k}]' for k in range(len(parts)))+f'concat=n={len(parts)}:v=0:a=1,asetpts=N/SR/TB[joined]')
    run(['-y','-stats_period','3','-nostats','-progress','mux.progress','-f','concat',
         '-safe','0','-i','sources.ffconcat',*inputs,'-filter_complex',';'.join(af),
         '-map','0:v:0','-map','[joined]','-c:v','copy','-c:a','flac','-compression_level','3',
         '-metadata','title=Stuck in Time | Ending 3 (TAS, resumed)','capture.partial.mkv'],d/'mux.log')
    last=int(re.findall(r'(?m)^frame=(\d+)',(d/'mux.progress').read_text())[-1])
    if last!=meta['total_frames']:raise ValueError(('Mux frame count',last,meta['total_frames']))
    (d/'capture.partial.mkv').rename(target)

def media_samples(path,meta):
    n=meta['game_seconds']
    def sample(s):
        b=sp.check_output([FF,'-nostdin','-loglevel','error','-ss',f'{s:.5f}','-i',str(path),
                           '-map','0:a:0','-t','4','-f','s16le','pipe:1'],creationflags=sp.CREATE_NO_WINDOW)
        a=np.frombuffer(b,'<i2').astype('int32')
        if len(a)<3*48000*2:raise ValueError(('Short audio',s))
        return int(np.max(np.abs(a)))
    tests=[2,n*.5,n-8]+[g['end_frame']/60+2 for g in meta['gap_details']]
    peaks=[sample(s) for s in tests]
    gaps=[sample(g['start_frame']/60+2) for g in meta['gap_details'] if g['seconds']>8]
    if min(peaks[:2]+peaks[3:])<4 or any(x>4 for x in gaps):raise ValueError(('Audio levels',peaks,gaps))
    return dict(sample_sec=tests,peak=peaks,silent_gap_peaks=gaps)

def sources_valid(parts):
    reports=[]
    for k,p in enumerate(parts):
        report=json.loads((p/'tas-result.json').read_text())
        ready=json.loads((p/'ready.json').read_text())
        sync=json.loads((p/'sync.json').read_text())
        assert report['game_closed'] and report['muxed'] and report['recording']
        assert 'PROCESS_LOOPBACK_ACTIVE pid='+str(ready['pid']) in (p/'audio.log').read_text()
        assert sync['audio_above_floor'] and sync['peak_pcm']>4
        down=set()
        clicks=0
        orig=False
        for ev in sb.iter_events(p):
            e=ev['event']
            if e=='record_ready':assert ev['pid']==ready['pid']
            if e in ('mouse','key'):
                key=ev.get('key','LMB')
                if ev['down']:
                    assert key not in down
                    down.add(key)
                else:
                    down.remove(key)
                    clicks+=int(key=='LMB')
            if e==('clean_tutorial' if k==0 else 'resume_checked'):orig=True
        assert not down and orig
        if k==len(parts)-1:assert report['continuation_complete'] and report['verified']
        reports.append(dict(source=p.name,pid=ready['pid'],clicks=clicks,frames=sync['video_frames'],
                            audio=sync['audio_above_floor'],discontinuities=sync['audio_summary']['discontinuities']))
    return reports

def write_chapters(d,meta,evidence):
    """Use playback positions, including menu footage and the whole interruption."""
    zero=meta['video_zeros_ns'][0]
    marks=[(0,'New Game and Tutorial')]
    for t,name in zip(evidence['times'][:-1],evidence['names'][1:]):
        marks.append(((t-zero)//ls.NS,'Final Loop (Ending 3)' if name=='Ending 3' else name))
    for detail in meta['gap_details']:
        marks.extend([(detail['start_frame']//60,'Recording Gap (Timer Running)'),
                      (detail['end_frame']//60,'Continue from the Same Save')])
    lines=[]
    for s,name in sorted(marks):
        m,s=divmod(s,60)
        h,m=divmod(m,60)
        lines.append(f'{h}:{m:02d}:{s:02d} {name}')
    (d/'chapters.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('tag')
    parser.add_argument('parts',nargs='+')
    args=parser.parse_args()
    if not all(re.fullmatch('[A-Za-z0-9_-]{1,48}',s) for s in [args.tag,*args.parts]):raise ValueError('Bad run tag')
    parts=[RUNS/p for p in args.parts]
    d=RUNS/args.tag
    if d in parts or len(parts)<2:raise ValueError('Expected separate sources')
    reports=sources_valid(parts)
    if (d/'continuation.json').exists():
        meta=json.loads((d/'continuation.json').read_text())
        if meta['parts']!=args.parts:raise ValueError('Inputs changed')
    else:meta=build_timeline(parts,d)
    print('Real time including interruption',clock(meta['timer_seconds']),'gap frames',meta['gaps'],flush=True)
    evidence=ls.build(d)
    assert evidence['mode']=='finish' and 'resumed' in evidence['category']
    assert evidence['end']-evidence['start']==meta['finish_ns']-meta['start_ns']
    marker=next(e for e in sb.iter_events(d) if e['event']=='finish')
    assert marker['panel']['settled']
    status=dict(mode='resumed',continuous=False,success=False,parts=reports,final_panel=marker['panel'],
                timer=ls.as_time(meta['finish_ns']-meta['start_ns'])[:-6],seconds=meta['game_seconds'],frames=meta['total_frames'],
                gap_seconds=[s['measured_gap_ns']/ls.NS for s in meta['gap_details']],category=evidence['category'])
    write_json(d/'tas-result.json',status)
    combine(d,parts,meta)
    status['raw_audio']=media_samples(d/'capture.mkv',meta)
    status['raw']=str(publish_raw(args.tag))
    print('Game-only video available:',status['raw'],flush=True)
    ls.write_files(d,evidence)
    write_chapters(d,meta,evidence)
    publish(d/'chapters.txt',OUTPUT/(args.tag+'-chapters.txt'))
    status['video']=str(export(args.tag))
    movie=Path(status['video'])
    status['audio']=media_samples(movie,meta)
    xml=ET.fromstring(ls.canonical((d/'run.lss').read_bytes()))
    assert xml.findtext('CategoryName')==evidence['category']
    assert xml.findall('Segments/Segment')[-1].findtext('SplitTimes/SplitTime/RealTime')==ls.as_time(meta['finish_ns']-meta['start_ns'])
    assert int(re.findall(r'(?m)^frame=(\d+)',(d/'livesplit.progress').read_text())[-1])==meta['total_frames']
    publish(d/'continuation.json',OUTPUT/(args.tag+'-continuation.json'))
    status.update(media_checked=True,success=True,splits=len(evidence['names']))
    write_json(d/'verification.json',status)
    write_json(d/'tas-result.json',status)
    publish(d/'verification.json',OUTPUT/(args.tag+'-verification.json'))
    print(json.dumps(status,ensure_ascii=True))
if __name__=='__main__':
    wake=c.windll.kernel32.SetThreadExecutionState
    ok=wake(c.c_ulong(0x80000001))
    try:main()
    finally:
        if ok:wake(c.c_ulong(0x80000000))
