"""One process owns game launch, normal play, game-only recording, close and export.

demo is a short clean-menu rehearsal with post-exit restoration.
run starts fresh in-game, keeps the resulting save, and never replaces a save file.
"""
from recorder.install_paths import STEAM
from pathlib import Path
import json,os,sys,shutil,time,subprocess as sp,ctypes as c,datetime,traceback,re,argparse
from recorder import capture as cap
import tas_displays
import tas_run as game
from tas_io import Events,EXE,DEFAULT,Stop,stats,read_snapshot
from tas_play import Runner,campaign,mark
from tas_ui import title_type
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT.parent/'outputs'/'TAS-recordings'
FILES=[DEFAULT,DEFAULT.parent/'savedgame_previous.save',DEFAULT.parent/'LoopOdyssey_volumes.save']
TESTS=('demo','three','first')
def duration_limit(mode):
    return 57600 if mode in ('run','resume') else 10800 if mode in ('three','first') else 1800
def check_capacity(mode):
    # Verify the full job before any in-game reset. The capture supervisor also
    # checks the remaining space independently every time it arms.
    required=cap.rg.plan_bytes(duration_limit(mode))+cap.rg.GB
    cap.rg.ensure_space(cap.ROOT,required)
    return required
def restore_after_demo(saved,files=None):
    # Keep only an in-memory copy across the two Steam processes. The main run
    # never enters this branch. No disk archive or rollback during gameplay.
    if game.running():raise Stop('Refusing to restore while the game is open')
    for path in (FILES if files is None else files):
        original=saved[path]
        if original is None:
            if path.exists():path.unlink()
        elif not path.exists() or path.read_bytes()!=original:
            import tempfile
            with tempfile.NamedTemporaryFile(dir=path.parent,suffix='.restore',delete=False) as f:
                f.write(original)
            os.replace(f.name,path)
        if (path.read_bytes() if path.exists() else None)!=original:
            raise Stop('Could not restore the state after the test')
def guard():
    if game.running():raise Stop('Please close Stuck in Time before launching the TAS')
    if not EXE.exists() or not STEAM.exists():raise Stop('Steam game installation not found')
    if tas_displays.virtual_mode():tas_displays.check_virtual_mode()
    if game.target()[2:]!=(2560,1440):raise Stop('Selected 2560 x 1440 display not available')
    if not cap.FF.exists():raise Stop('Local recording binary not found')
    from recorder.ls_splits import core
    core()
    game.refs();game.title_refs();game.markers()
    import live_policy
    if not callable(live_policy.decide):raise Stop('Planner is not installed')
    live_policy._setup()  # Validate the selected preset before any in-game save reset.
def close_own(g,d):
    pid=getattr(g,'pid',None)
    if not pid and (d/'game.pid').is_file():
        pid=int((d/'game.pid').read_text().strip())
    h=g.h
    if pid and not cap.owner(h,pid):
        ret=cap.find_window(pid)
        if ret:h=ret[0]
    if h and pid and cap.owner(h,pid):
        if not g.u.PostMessageW(c.c_void_p(h),0x10,0,0):raise Stop('Close request failed')
        g.events('close_game',pid=pid)
    cutoff=time.monotonic()+35
    while game.running() and time.monotonic()<cutoff:time.sleep(.35)
    if game.running():raise Stop('Game did not close. Close it from the game menu.')
    time.sleep(1.6)
    g.events('game_closed',pid=pid)
def publish(source,dest):
    if not dest.exists():
        try:os.link(source,dest)
        except OSError:shutil.copy2(source,dest)
    if dest.stat().st_size!=source.stat().st_size:raise Stop('Output name conflict')
    return dest

def publish_raw(tag):
    # Original game-only video and timing evidence remain usable even if
    # compositing is interrupted. A hardlink avoids a second multi-GB copy.
    d=cap.RUNS/tag
    OUTPUT.mkdir(parents=True,exist_ok=True)
    raw=publish(d/'capture.mkv',OUTPUT/(tag+'-game.mkv'))
    for name in ('tas.jsonl','sync.json'):
        shutil.copy2(d/name,OUTPUT/(tag+'-'+name))
    return raw

def export(tag):
    d=cap.RUNS/tag
    publish_raw(tag)
    movie=d/'livesplit.mp4'
    if not movie.exists():
        sp.run([sys.executable,'-B',str(ROOT/'recorder'/'ls_render.py'),tag],cwd=ROOT,creationflags=sp.CREATE_NO_WINDOW,check=True)
    if movie.stat().st_size<50000:raise Stop('Output video is empty')
    # Read stream descriptions and decode a sample of the delivered audio/video.
    probe=sp.run([str(cap.FF),'-hide_banner','-nostdin','-i',str(movie),'-t','0.3','-map','0:v:0','-map','0:a:0','-f','null','-'],
                 capture_output=True,creationflags=sp.CREATE_NO_WINDOW)
    (d/'export-check.txt').write_bytes(probe.stderr)
    if probe.returncode or not all(k in probe.stderr for k in (b'3072x1440',b'60 fps',b'48000 Hz',b'stereo')):
        raise Stop('Final stream verification failed')
    for name,suffix in [('run.lss','.lss'),('splits.csv','-splits.csv')]:
        shutil.copy2(d/name,OUTPUT/(tag+suffix))
    return publish(movie,OUTPUT/(tag+'-LiveSplit.mp4'))

def write_json(p,obj):
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
    os.replace(tmp,p)

def session_run(mode,tag,loops,*,record=True,defer_reads=True,resume=None):
    guard()
    demo=mode in TESTS
    prepare=mode=='prepare'
    if not demo and mode not in ('run','prepare','resume'):raise ValueError(mode)
    if (mode=='resume')!=(resume is not None):raise Stop('Missing or unexpected continuation')
    if (prepare or resume is not None)!=DEFAULT.exists():raise Stop('Unexpected save state before launch')
    if record:
        session=cap.Session(tag,width=2560,seconds=duration_limit(mode),wait=120)
        d=session.start()
    else:
        if mode not in ('prepare','demo'):raise Stop('Timing only is limited to demo')
        session=None
        d=cap.RUNS/tag
        d.mkdir(parents=True,exist_ok=False)
    out=Events(d)
    g=Runner(out,record=record)
    g.defer_reads=defer_reads
    report=dict(mode=mode,run=tag,success=False,recording=False,game_closed=False,restored=False,errors=[],
                defer_reads=defer_reads)
    launched=False;watch=False
    def save():write_json(d/'tas-result.json',report)
    def failure(stage,exc):
        detail=stage+' / '+str(exc)
        report['errors'].append(detail)
        out('error',detail=detail)
        with (d/'tas-failure.log').open('a',encoding='utf8') as f:traceback.print_exc(file=f)
    try:
        save()
        watch=bool(g.k.SetThreadExecutionState(c.c_ulong(0x80000003)))
        out('phase',phase='Main menu',action='Arming game capture' if record else 'Timing only, no recorder')
        if game.running():raise Stop('Another game instance was started')
        steam=STEAM
        sp.Popen([str(steam),'-applaunch','1814010'],cwd=steam.parent,creationflags=sp.CREATE_NO_WINDOW)
        launched=True
        g.attach(55)
        out('launched',pid=g.pid,hwnd=g.h)
        g.wait(.35)
        if not tas_displays.virtual_mode() and g.box()[2:] in ((2560,1440),(1920,1080),(1280,720)):g.park()
        if record:
            info=session.wait_ready(timeout=40,require_sound=True)
            if info['pid']!=g.pid or int(info['hwnd'])!=g.h:raise Stop('Recorder and TAS attached to different targets')
            report['recording']=True;save()
            out('record_ready',pid=g.pid,peak=info['peak'])
        else:
            out('record_disabled',pid=g.pid)
            g.wait(1.25)  # Let the title window settle before moving it.
        game.menu(g);g.park()
        if tas_displays.virtual_mode():
            info=tas_displays.virtual_screen(tas_displays.inventory())
            if g.box()!=info['rect'] or info['rect'][2:]!=(2560,1440):raise Stop('Virtual placement check failed')
            out('virtual_display',**info)
            report['virtual_display']=info
            save()
        if record:game.soundcheck(g)
        g.wait(.65)
        if record:session.check()
        title=g.frame('title')
        if title_type(title)!=('existing' if DEFAULT.exists() else 'new'):
            raise Stop('Unrecognized main menu')
        if record:mark(d,'menu',title[130:633,345:1090])
        if prepare:
            if title_type(g.frame('title'))!='existing':raise Stop('Existing save button not recognized')
            out('status',status='Preparing New Game in the game menu')
            g.display=None
            g.click(641,498)
            if DEFAULT.exists():raise Stop('In-game reset not confirmed')
            g.wait(1.25)
            game.menu(g);g.wait(.5)
            title=g.frame('title')
            if title_type(title)!='new' or DEFAULT.exists():raise Stop('Expected New Game after reset')
            if record:mark(d,'new-game',title[130:633,345:1090])
            report.update(outcome='new-game',verified=True)
        elif resume is not None:
            # Continue is a separate, explicitly labelled recording. It never
            # enters the reset path, replaces saves, or starts a fresh timer.
            from tas_continue import continue_final
            report['resumed_from']=resume['tag']
            report['outcome']=continue_final(g,resume)
            report['verified']=report['outcome']=='ending3'
        else:
            a=game.tutorial(g,reset=False)
            out('clean_tutorial',**stats(a))
            if record:session.check()
            report['outcome']=campaign(g,a,limit=loops if mode=='demo' else None,
                                       through=mode if mode in ('three','first') else None)
            report['verified']=report['outcome']==(mode if demo else 'ending3')
        save()
    except BaseException as e:
        out('interrupted',status='Run interrupted')
        failure('play',e)
        try:
            if record and g.h and g.u.GetForegroundWindow()==g.h:mark(d,'failure',g.frame())
        except Exception:pass
    finally:
        g.release()
        try:
            if record:
                stopped=session.stop(timeout=45)
                report['capture_stop']=stopped
                if report['recording'] and (stopped.get('cause')!='requested' or stopped.get('video_rc')!=0 or stopped.get('audio_rc')!=0):
                    raise Stop('Recorder stop was not clean')
        except BaseException as e:failure('stop',e)
        if launched:
            try:
                close_own(g,d);report['game_closed']=True
                if tas_displays.virtual_mode():
                    report['cursor_returned']=tas_displays.unpark_after_exit(getattr(g,'park_xy',None))

            except BaseException as e:failure('game shutdown',e)
        save()
        try:
            if record and (report['recording'] or (d/'ready.json').exists()):
                out('status',status='Game closed. Combining video and game sound.')
                session.finish(timeout=7200)
                report['muxed']=True;save()
        except BaseException as e:failure('mux',e)
        out.close()
        if watch:g.k.SetThreadExecutionState(c.c_ulong(0x80000000))
        completed=bool(report.get('verified') and (not record or report.get('muxed')) and report.get('game_closed') and not report['errors'])
        report['success']=prepare and completed
        save()
    return completed

def execute(mode,tag,loops,*,record=True,defer_reads=True):
    guard()
    if mode not in (*TESTS,'run'):raise ValueError(mode)
    if not record and mode!='demo':raise Stop('Timing only is limited to demo')
    if record:check_capacity(mode)
    options={} if record else {'record':False}
    if not defer_reads:options['defer_reads']=False
    if (cap.RUNS/tag).exists():raise Stop('Run directory already exists')
    # The in-game Delete Save button uses game_restart. A fresh Steam process
    # avoids carrying game_restart's Steamworks state into the first GO.
    prepare=DEFAULT.exists()
    pre=tag+'_reset' if prepare else tag
    if len(pre)>48 or (cap.RUNS/pre).exists():raise Stop('Use a shorter unique name')
    saved={p:p.read_bytes() if p.exists() else None for p in FILES} if mode in TESTS else None
    dest=cap.RUNS/tag
    try:
        if prepare:
            if not session_run('prepare',pre,loops,**options):return False
            if game.running() or DEFAULT.exists():raise Stop('Fresh launch requires a closed game and empty slot')
            time.sleep(1.5)
        confirmed=session_run(mode,tag,loops,**options)
    finally:
        if saved is not None and not game.running() and (cap.RUNS/pre/'tas-result.json').is_file():
            restore_after_demo(saved)
            saved.clear()
            f=(dest if dest.is_dir() else cap.RUNS/pre)/'tas-result.json'
            if f.is_file():
                r=json.loads(f.read_text(encoding='utf8'))
                r.update(restored=True)
                write_json(f,r)
            print('Original state restored after the rehearsal.',flush=True)
    f=dest/'tas-result.json'
    report=json.loads(f.read_text(encoding='utf8'))
    if not record:
        report['success']=bool(confirmed and report.get('restored') and not report.get('recording'))
        write_json(f,report)
        print(json.dumps(report,ensure_ascii=True),flush=True)
        return report['success']
    if not report.get('muxed'):return False
    wake=c.windll.kernel32.SetThreadExecutionState
    watch=bool(wake(c.c_ulong(0x80000001)))
    try:
        report['raw_video']=str(publish_raw(tag))
        write_json(f,report)
        print('Game-only video available:',report['raw_video'],flush=True)
        print('Rendering LiveSplit Core after recording. The computer is free to use.',flush=True)
        report['video']=str(export(tag))
        report['splits']=str(OUTPUT/(tag+'.lss'))
        report['success']=confirmed
    except BaseException as e:
        report['errors'].append('export / '+str(e))
        with (dest/'tas-failure.log').open('a',encoding='utf8') as log:traceback.print_exc(file=log)
    finally:
        if watch:wake(c.c_ulong(0x80000000))
        write_json(f,report)
    return report['success']

def verify_finished(tag):
    from tas_verify_recording import verify
    d=cap.RUNS/tag
    f=d/'tas-result.json'
    report=json.loads(f.read_text(encoding='utf8'))
    try:
        verify(tag)
    except Exception as exc:
        report.update(success=False,media_checked=False)
        report['errors'].append('Final recording check / '+repr(exc))
        with (d/'tas-failure.log').open('a',encoding='utf8') as log:
            traceback.print_exc(file=log)
    else:
        report.update(media_checked=True)
    write_json(f,report)
    print(json.dumps(report,ensure_ascii=True),flush=True)
    return report['success']

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=[*TESTS,'run','export','check'])
    parser.add_argument('--tag')
    parser.add_argument('--defer-reads',action=argparse.BooleanOptionalAction,default=True,
                        help='defer TAS screen reads during predicted gameplay (default on)')
    parser.add_argument('--no-record',action='store_true',help='demo only: skip all video and audio capture, keep timing events')
    parser.add_argument('--virtual',action='store_true',help='require the 2560 x 1440 Virtual Display Driver monitor')
    parser.add_argument('--loops',type=int,default=6,help='demo only')
    args=parser.parse_args()
    if args.no_record and args.mode!='demo':parser.error('--no-record is for demo only')
    tas_displays.select_virtual(args.virtual)
    tag=args.tag or 'sit_'+args.mode+'_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    if not re.fullmatch('[A-Za-z0-9_-]{1,48}',tag) or not 1<=args.loops<=20:parser.error('Invalid demo count or tag')
    if args.mode=='export':
        if not args.tag:parser.error('Tag required')
        print(export(tag));return 0
    if args.mode=='check':
        guard();print('Ready',game.target(),cap.FF,'main run space checked',check_capacity('run'));return 0
    print('TAS',args.mode,tag,'| F7 stops input. Keep the game in front.',flush=True)
    print('Session folder',cap.RUNS/tag,flush=True)
    if not execute(args.mode,tag,args.loops,record=not args.no_record,defer_reads=args.defer_reads):return 1
    if args.no_record:return 0
    return 0 if verify_finished(tag) else 2
if __name__=='__main__':sys.exit(main())
