"""Stuck in Time, game build 8499478. Offline audit by default.
Only live subcommands send ordinary keyboard and mouse events.
No external creation, replacement or deletion of game saves."""
from recorder.install_paths import STEAM
from pathlib import Path
import os,sys,time,re,json,subprocess as sp,traceback,datetime,ctypes
from tas_io import Game,Stop,Events,EXE,ROOT,DEFAULT,changes,active,stats,read_snapshot
from tas_ui import match,state,markers,refs,title_type,title_refs
from tas_displays import target,displays
import tas_forest, tas_city, tas_late
RUNDIR=ROOT/'recorder/runs';REC=ROOT/'recorder/capture.py'
RATS='WDTTAAESSTWWESSEWWEDSSSTSSEEDDDDDDDDSEEAAAEE'
def decide(a,diagnostic=False):
    if not a['PlayerData'].get('HasPassword'):
        plan=tas_forest.choose(a)
    else:
        plan=tas_city.choose(a)
        if plan is None:plan=tas_late.choose(a,diagnostic=diagnostic)
        elif plan.get('failure') and len(plan['keys'])>1:
            # The city simulator appends a failing action BEFORE checking
            # resources. Bank the successful prefix and save the wasted fight.
            attempt=tas_city._simulate(a,plan['keys'])
            if isinstance(attempt,tas_city.Run) and attempt.failed and attempt.keys==plan['keys']:
                shorter=tas_city._simulate(a,plan['keys'][:-1])
                if not shorter.failed:
                    plan={**plan,'keys':shorter.keys,'seconds':round(shorter.ticks/60,2)}
    if not plan or not plan.get('keys') or not re.fullmatch('[WASDTER]+',plan['keys']):raise Stop('No valid plan')
    if plan.get('final'):
        if not (plan['keys'].endswith('E') and plan.get('checkpoints',[])[-1]['name']=='Ending 3' and plan['hp']>0 and plan['mana']>0):raise Stop('Missing endgame conditions')
    return plan
def clean(a):
    s=stats(a)
    if (s['loop']!=0 or s['rodent']!=0 or active(a) or a['PlayerData']['HasPassword']
        or any(a['SavedActionListData']) or any(v.get('Lvl',0) or v.get('Xp',0) for v in a['SkillsData']['Skills'].values())
        or any(v.get(k,0) for k in ['CXp','IXp','SXp','FXp'] for v in a['ElementData']+a['TerrainData'])):
        raise Stop('New game has existing progress')
def emit_phase(g,p):
    g.events('phase',phase=p['phase'].capitalize(),action=p['action'])
    g.events('decision',reason=p.get('reason',''),seconds=p['seconds'],route=p['keys'],checkpoints=p.get('checkpoints',[]))
def menu(g):
    g.display=None
    g.wait(.8)
    full=target()
    g.move_to_display(full)
    g.move(710,16);im=g.frame('title')
    if match(im)!='menu':
        # Splash art has a large red/gold logo. Stay away from destructive controls.
        r,gr,b=im[130:425,435:845].transpose(2,0,1)
        if ((r>95)&(r>gr*1.3)&(r>b*1.25)).mean()<.035:raise Stop('Unknown title screen')
        g.click(640,172)
    g.wait_screen('menu')
    if g.box()!=full:
        g.wait(.52)
        g.click(565,457);g.wait(.84)
        g.move(710,16)
    g.wait_screen('menu')
    g.events('display',game=g.box(),target=full,displays=displays())
    if g.box()!=full or full[2:]!=(2560,1440):raise Stop('Expected QHD fullscreen, got %s for %s'%(g.box(),full))
    g.display=full
    g.events('status',status='Main menu')
def tutorial(g,reset=False):
    if DEFAULT.exists():
        if not reset:raise Stop('A save exists. The ordinary run never clears it.')
        if g.display!=target() or g.box()!=g.display:raise Stop('Display changed before reset')
        # A distinct, explicitly requested mode only. The button animates for 30 frames.
        g.wait_screen('menu')
        g.wait(.4)
        if title_type(g.frame('title'))!='existing':raise Stop('Continue and Delete Save not confirmed')
        g.events('status',status='In-game Delete Save')
        g.display=None
        g.click(641,498,.79)
        g.wait(1.25)
        if DEFAULT.exists():raise Stop('In-game reset was not confirmed')
        menu(g)
    g.move(710,16);g.wait_screen('menu');g.wait(.35)
    if DEFAULT.exists() or title_type(g.frame('title'))!='new':raise Stop('New Game not confirmed')
    g.events('phase',phase='Tutorial',action='New game')
    g.click(641,347,start=True)
    for k in ('story1','story2','story3'):
        g.wait_screen(k,12)
        g.click(1194,641)
    g.wait_screen('tutorial')
    g.move(710,16);g.wait(.08);g.idle()
    a=g.snapshot();clean(a)
    p=dict(phase='tutorial',action='Two rats and the bonfire',keys=RATS,seconds=56)
    emit_phase(g,p);g.edit(a,RATS);g.play(p)
    g.wait_screen('panel7')
    g.click(735,563);g.wait_screen('panel8')
    g.click(643,551);g.wait_screen('cleared')
    g.move(710,16);g.idle()
    a=g.snapshot()
    if stats(a)['loop']!=0 or active(a) or a['SkillsData']['Skills']['RodentAffinity']['Xp']!=110:
        raise Stop('Tutorial reward or clear state mismatch')
    return a
def signature(a):
    # Excludes timers and temporary player stats.
    pl=a['PlayerData']
    return (tuple(pl.get(k) for k in ('HasPassword','ChancelorGhostHasSpoken','MountainMapResearch','EndCristal01')),
        tuple((int(v.get('Lvl',0)),int(v.get('Xp',0))) for v in a['SkillsData']['Skills'].values()),
        sum(int(v[k]) for v in a['ElementData'] for k in ('FXp','IXp','SXp','CXp')),
        sum(int(v['CXp']) for v in a['TerrainData']))
def campaign(g,a,limit=4000):
    stalled=0;identical=0;last=None;fails=0
    for i in range(limit):
        n=stats(a)['loop']
        if a['BonusSecondsData'] and isinstance(a['BonusSecondsData'],dict):
            if a['BonusSecondsData'].get('IsBonusTimeOn'):raise Stop('Offline bonus enabled')
        p=decide(a)
        same=(p['keys']==last)
        identical=identical+1 if same else 0
        if identical>650:raise Stop('Same route cap')
        emit_phase(g,p)
        # Try a fast release cadence. Each mismatch causes a new observed diff.
        a=g.edit(a,p['keys']);before=signature(a)
        if n!=stats(a)['loop']:raise Stop('Counter changed before GO')
        last=p['keys']
        start=time.perf_counter()
        if g.play(p):return
        dt=time.perf_counter()-start
        a=g.snapshot()
        if active(a)!=last or stats(a)['loop']!=n+1:raise Stop('Stale save or wrong loop count')
        g.events('result',loop=n+1,seconds=dt,projected=p['seconds'])
        stalled=stalled+1 if before==signature(a) else 0
        if stalled>=3:raise Stop('No permanent progress in three loops')
        fails=fails+1 if p.get('final') else 0
        if fails>=2:raise Stop('Final attempt returned without the third ending')
    raise Stop('Loop safety limit')
def ready(folder,seconds=25):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if (folder/'ready.json').is_file():return json.loads((folder/'ready.json').read_text())
        if (folder/'stop').exists():break
        time.sleep(.06)
    raise Stop('Recorder was not ready')
def soundcheck(g,seconds=6):
    # Check before an in-game reset. WASAPI sends dither at 1 even when
    # the game is producing no sound.
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            lines=(g.events.folder/'audio.csv').read_text().splitlines()[1:]
            if any(len(row.split(','))>=3 and int(row.split(',')[2])>3 for row in lines):
                return
        except (OSError,ValueError):pass
        g.wait(.12)
    raise Stop('No game audio above the noise floor. Existing save left untouched.')
def wait_mux(folder,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if (folder/'capture.mkv').is_file():return True
        if (folder/'events.jsonl').exists() and '"error"' in (folder/'events.jsonl').read_text()[-320:]:break
        time.sleep(.5)
    return False
def running():
    return b'loopodyssey.exe' in sp.check_output(['tasklist','/FI','IMAGENAME eq LoopOdyssey.exe','/FO','CSV','/NH'],creationflags=sp.CREATE_NO_WINDOW).lower()
def start(args):
    if running():raise Stop('Start with the game closed')
    if target()[2:]!=(2560,1440):raise Stop('Please turn on the large QHD monitor before starting. Screens: '+str(displays()))
    if args.mode=='run' and DEFAULT.exists() and not args.reset_through_menu:raise Stop('Existing game left untouched. No permission to click Delete Save.')
    refs();markers();title_refs()
    folder=RUNDIR/args.tag
    if folder.exists():raise Stop('Pick a fresh run name')
    cmd=[sys.executable,'-B',str(REC),'start',args.tag,'--width','2560','--seconds',str(90 if args.mode=='title-check' else args.seconds)]
    sp.run(cmd,check=True,creationflags=sp.CREATE_NO_WINDOW)
    out=Events(folder);g=Game(out,period=args.period_ms/1000)
    awake=False
    try:
        # Keep Windows awake only while the game and capture are running.
        awake=bool(g.k.SetThreadExecutionState(ctypes.c_ulong(0x80000003)))
        out('phase',phase='Main menu',action='Waiting for game capture')
        # Steam replaces a directly launched bootstrap process. Use the actual
        # game process from the start so the audio target survives launch.
        steam=STEAM
        sp.Popen([str(steam),'-applaunch','1814010'],cwd=steam.parent)
        g.attach()
        ready(folder);menu(g)
        soundcheck(g)
        if args.mode=='title-check':
            # No New Game, Continue, or Delete Save in this mode.
            g.wait(7.0)
            if title_type(g.frame('title'))!=('existing' if DEFAULT.exists() else 'new'):raise Stop('Title controls not confirmed')
            out('status',status='Menu test complete')
            return
        a=tutorial(g,args.reset_through_menu)
        campaign(g,a)
    except BaseException as exc:
        out('error',detail=str(exc));raise
    finally:
        if awake:g.k.SetThreadExecutionState(ctypes.c_ulong(0x80000000))
        g.release()
        out.close()
        (folder/'stop').touch()
        done=wait_mux(folder,21600)
        if args.mode=='title-check' and args.close_after_check and g.h and g.u.GetForegroundWindow()==g.h:
            # Finish WGC before destroying its capture target. Only this
            # read-only smoke test exits the game automatically.
            g.u.PostMessageW(ctypes.c_void_p(g.h),0x10,0,0)
        if not done:
            if sys.exc_info()[0] is None:raise Stop('Recording did not finalize')
        elif not args.raw_only:
            sp.run([sys.executable,'-B',str(ROOT/'recorder/sidebar.py'),args.tag],check=True,creationflags=sp.CREATE_NO_WINDOW)
if __name__=='__main__':
    import argparse
    ag=argparse.ArgumentParser(description=__doc__)
    ag.add_argument('mode',nargs='?',choices=['audit','title-check','run'],default='audit')
    ag.add_argument('--tag',default='sit_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    ag.add_argument('--seconds',type=int,default=432000)
    ag.add_argument('--period-ms',type=float,default=20)
    ag.add_argument('--reset-through-menu',action='store_true',help='DESTRUCTIVE. Hold Delete Save in the real game before starting. No external save replacement.')
    ag.add_argument('--close-after-check',action='store_true')
    ag.add_argument('--raw-only',action='store_true')
    args=ag.parse_args()
    if not re.fullmatch('[A-Za-z0-9_-]{1,48}',args.tag) or not 17<=args.period_ms<=95:ag.error('Invalid run name or key period')
    if args.mode=='audit':
        from tas_audit import audit
        audit()
    else:start(args)
