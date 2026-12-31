"""In-game inputs and observations for the unattended third-ending speedrun."""
import ctypes as c
from ctypes import wintypes
import time,re,json
from PIL import Image
from tas_io import Game,Stop,stats,active,state
from tas_run import signature,emit_phase
from tas_ui import match
from v0late_edit import plan_chunk
from v0late_marker import detect
from v0sync import Sync
from v0liveio import Live
from tas_displays import displays,virtual_mode
PARK=(1279,719)

def mark(folder,name,im):
    Image.fromarray(im.astype('uint8')).save(folder/(name+'.png'))

def check_plan(p):
    text=p.get('keys','')
    if not (re.fullmatch('[WASDTER]{1,150000}',text) and 0<p['seconds']<86400):
        raise Stop('Invalid plan')
    if p.get('final') and (not text.endswith('E') or not p.get('checkpoints') or p['checkpoints'][-1]['name']!='Ending 3'):
        raise Stop('Unverified final route')
    return p

class Runner(Sync):
    """Foreground-only TAS. Reads ordinary O saves and never writes a game state."""
    archive_exact=False
    defer_reads=True
    frame_calls=0
    def __init__(self,out,*,record=True):
        super().__init__(out,record=record,period=.023)
        self.next_park=0
        self.park_xy=None
        self.menu_mouse=False
        self.window_capture=False
        self.playing=False
        self.prepared=False
        self.pending=None
    def frame(self,kind='state'):
        if kind not in ('state','title','ending'):raise Stop('Unexpected TAS capture area')
        self.frame_calls+=1
        return super().frame(kind)
    def move_to_display(self,dest):
        # Avoid parking the pointer back on the old monitor during the move.
        self.park_xy=None
        if not virtual_mode():return super().move_to_display(dest)
        self._require_focus()
        count=len(displays())
        initial=self._client_bounds()
        if not initial:raise Stop('Missing window before display move')
        # Use the ordinary Windows move-monitor hotkey, allowing intermediate
        # displays in a 3+ monitor setup. No game key is sent between screens.
        left=dest[0]<initial[0]
        arrow='LEFT' if left else 'RIGHT'
        for step in range(count+1):
            self._require_focus()
            box=self._client_bounds()
            if not box:raise Stop('No window during display move')
            x,y,w,h=box
            self.events('display_position',actual=box,target=dest)
            if dest[0]<=x+w/2<dest[0]+dest[2] and dest[1]<=y+h/2<dest[1]+dest[3]:return
            if step==count:break
            down=[]
            try:
                for key,vk in [('WIN',91),('SHIFT',16),(arrow,37 if left else 39)]:
                    if self.u.GetForegroundWindow()!=self.h:raise Stop('Focus lost on display move')
                    self.u.keybd_event(vk,self.u.MapVirtualKeyW(vk,0),int(vk!=16),0)
                    down.append((key,vk))
                    self.events('key',key=key,down=True)
                    time.sleep(.03)
            finally:
                for key,vk in reversed(down):
                    self.u.keybd_event(vk,self.u.MapVirtualKeyW(vk,0),2+int(vk!=16),0)
                    self.events('key',key=key,down=False)
            self.wait(.5)
        raise Stop('Windows could not move game to the selected virtual display')
    def _display_changed(self,box):
        # After the menu, no client size other than the chosen QHD display is
        # usable. Wait out a transient resize without input or pausing the clock.
        original=self.display
        start=time.monotonic()
        self.events('resize',expected=original,actual=box)
        if self.held or self.left:
            raise Stop(f'Game changed size during input: {box}')
        stable=None
        stable_box=None
        last=None
        while True:
            self._require_focus()
            now=time.monotonic()
            try:monitors=displays()
            except (RuntimeError,OSError):monitors=[]
            current=self._client_bounds()
            if last!=(current,monitors):
                self.events('resize_sample',actual=current,displays=monitors)
                last=(current,monitors)
            valid=bool(monitors and current==monitors[0] and current and
                       (current==original or (virtual_mode() and current[2:]==original[2:])))
            if valid:
                if stable is None or stable_box!=current:stable=now;stable_box=current
                elif now-stable>=.30:
                    self._require_focus()
                    if current!=original:
                        self.display=current
                        # After a hotplug, the desktop can keep presenting the surface
                        # at its previous location even though ClientToScreen changed.
                        # WGC reads the same small rectangles relative to the game.
                        self.window_capture=True
                        self.park_xy=(current[0]+current[2]-1,current[1]+current[3]-1)
                        self.next_park=0
                    self.events('resize_recovered',seconds=round(now-start,3),actual=current)
                    self.alarm=0
                    return current
            else:stable=None
            if now-start>=8:
                raise Stop(f'Game did not return to {original} within 8s. Last area {current}, displays {monitors}')
            time.sleep(.05)
    def check(self):
        super().check()
        t=time.monotonic()
        if self.park_xy and not self.menu_mouse and t>=self.next_park:
            self.next_park=t+.20
            p=wintypes.POINT()
            if self.u.GetCursorPos(c.byref(p)) and (p.x,p.y)!=self.park_xy:
                if self.u.WindowFromPoint(wintypes.POINT(*self.park_xy))!=self.h:
                    raise Stop('Park position occluded')
                if not self.u.SetCursorPos(*self.park_xy):raise Stop('Cannot park cursor')
                self.events('move',x=PARK[0],y=PARK[1],park=True,physical=self.park_xy,origin=self.box()[:2])
    def park(self):
        self.park_xy=None
        x,y,w,h=self.box()
        pt=(x+w-1,y+h-1)
        if self.u.WindowFromPoint(wintypes.POINT(*pt))!=self.h:
            # A graphics window can still be resizing after a fullscreen toggle.
            pt=(x+w-2,y+h-2)
            if self.u.WindowFromPoint(wintypes.POINT(*pt))!=self.h:
                raise Stop('Game corner is covered')
        if not self.u.SetCursorPos(*pt):raise Stop('Cannot park cursor')
        self.park_xy=pt
        self.events('move',x=PARK[0],y=PARK[1],park=True,physical=pt,origin=(x,y))
    def move(self,x,y):
        if (x,y) in (PARK,(710,16)):return self.park()
        return super().move(x,y)
    def click(self,x,y,hold=.042,start=False):
        self.menu_mouse=True
        self.park_xy=None
        try:
            if (x,y)==(641,498):
                from tas_io import DEFAULT
                if not DEFAULT.exists():raise Stop('No save to clear')
                self.move(x,y);self.wait(.09)
                self.left=True
                try:
                    self.u.mouse_event(2,0,0,0,0)
                    self.events('mouse',x=x,y=y,down=True)
                    end=time.monotonic()+4
                    while DEFAULT.exists() and time.monotonic()<end:self.wait(.024)
                finally:
                    self.u.mouse_event(4,0,0,0,0);self.left=False
                    self.events('mouse',x=x,y=y,down=False)
                self.wait(.28)
            else:super().click(x,y,hold,start)
        finally:self.menu_mouse=False
        if (x,y)==(565,457):self.wait(.4)
        self.park()
    def edit(self,a,keys):
        self.park()
        if active(a)==keys:
            self.events('reuse',steps=len(keys))
            return a
        if max(len(keys),len(active(a)))<=900:
            self.period=min(.050,max(self.min_period,self.period))
            try:return Live.edit(self,a,keys)
            except Stop as e:
                if str(e)!='Action list mismatch':raise
                self.idle();a=self.snapshot()
        return Sync.edit(self,a,keys)
    def forecast_plan(self,a,p):
        # Provisional edits affect only the separate editor. No Space / toggles.
        # On GO's return, re-read the list and all skill/XP gains and replan.
        if p.get('final') or p['seconds']<6:return
        import live_policy
        try:
            new=live_policy.predict(a,p,getattr(self,'preview_allowed',None))
            if not new or not re.fullmatch('[WASDTER]{1,150000}',new) or new==active(a):return
            count=min(260,int(max(0,p['seconds']-4)/max(.11,self.period*3.5)))
            if not count:return
            steps,expected=plan_chunk(a,new,count)
            if not expected or not steps or len(expected)>950:return
        except Exception as ex:
            self.events('preview_skip',reason=str(ex))
            return
        return steps,expected
    def apply_forecast(self,plan):
        if not plan:return
        steps,expected=plan
        if state(self.frame())!='busy':return
        self.events('preview',groups=len(steps),length=len(expected))
        self.pending=expected
        # This work overlaps gameplay. Give distinct key releases a full
        # extra polling interval so movement and combat don't swap on a slow frame.
        prior=self.period
        self.period=max(.037,self.period)
        try:
            self.enter(steps)
        finally:
            self.period=prior
        self.prepared=True
    def run_loop(self,p,a=None):
        self.idle()
        final=p.get('final',False);training=p.get('phase')=='tutorial'
        # For a long final run, only use an explicit, matching ending checkpoint.
        # Resume well before the ending so the timestamp still comes from a
        # live visual transition, never from the simulated duration.
        last_check=(p.get('checkpoints') or [{}])[-1]
        finish_at=last_check.get('at') if final and last_check.get('name')=='Ending 3' else None
        timed_final=(final and p['seconds']>=120 and isinstance(finish_at,(float,int))
                     and abs(finish_at-p['seconds'])<1)
        defer=getattr(self,'defer_reads',False) and p['seconds']>=6 and (not final or timed_final)
        reads_before=self.frame_calls if defer else None
        self.events('play')
        begin=time.perf_counter()
        self.tap('SPACE',max(.044,2*self.period))
        preview=None
        if defer:
            # The forecast uses only the pre-GO snapshot. Do not read pixels
            # or send preview keystrokes until the final part of the loop.
            if a is not None and not training and not final:preview=self.forecast_plan(a,p)
            lead=max(30.,p['seconds']*.1) if final else 1.25
            if preview:
                steps=preview[0]
                edges=len(steps)+sum(k=='BACK' or k==n or s!=t
                    for (k,s),(n,t) in zip(steps,steps[1:]))
                lead=max(lead,1.05+(edges+2)*max(.037,self.period))
            delay=max(0,p['seconds']-lead)
            self.events('read_pause',projected=p['seconds'],until=delay,lead=lead)
            # Game.wait still checks foreground, F7, window bounds and recorder.
            self.wait(max(0,delay-(time.perf_counter()-begin)))
            count=self.frame_calls-reads_before
            self.events('read_resume',elapsed=time.perf_counter()-begin,reads=count)
            if count:raise Stop('Unexpected frame read during the GO wait')
        confirm_from=time.perf_counter()
        busy=False;unknown=None;ready=None;markers=0;fade_ns=None;started=False
        last=-1
        while time.perf_counter()-begin<max(150,2.5*p['seconds']+100):
            self.wait(.035 if not busy or training else .22 if final else .118)
            im=self.frame();q=state(im)
            dt=time.perf_counter()-begin
            if q=='busy':busy=True
            if training and q!='busy' and match(self.frame('title'))=='panel7':return False
            if defer and not busy:
                if not training and q=='ready' and state(self.frame())=='ready':
                    # An early completion or a missed GO. campaign checks the
                    # saved loop counter before planning or sending new input.
                    self.events('ready_before_busy',seconds=dt)
                    return False
            if not busy and time.perf_counter()-confirm_from>8:raise Stop('Could not confirm GO')
            if not busy:continue
            if not started and q=='busy' and a is not None and not final and not training:
                started=True
                self.apply_forecast(preview if defer else self.forecast_plan(a,p))
                continue
            if final and int(dt/45)>last:
                last=int(dt/45)
                self.events('progress',seconds=dt,screen=q)
            if q=='ready':
                if ready is None:ready=dt
                if (not final and state(self.frame())=='ready') or dt-ready>2:return False
            else:ready=None
            if q in ('ready','busy'):
                unknown=None;markers=0;fade_ns=None
                continue
            if unknown is None:
                unknown=dt;fade_ns=time.perf_counter_ns()
                if final:
                    self.events('pending_end',at_ns=fade_ns)
            if final:
                im=self.frame('ending')
                if unknown==dt:mark(self.events.folder,'ending-start',im)
                panel=detect(im)
                if panel:
                    markers+=1
                    if panel['settled'] and markers>=2:
                        self.events('finish',at_ns=fade_ns,verified_ns=time.perf_counter_ns(),panel=panel)
                        mark(self.events.folder,'ending-3',im)
                        self.wait(3.0)
                        self.events('epilogue',status='Third ending confirmed')
                        return True
                else:markers=0
            if dt-unknown>(90 if final else 3):
                mark(self.events.folder,'unexpected',im)
                raise Stop('Unexpected screen during loop')
        raise Stop('GO timeout')
    def play(self,p):
        return self.run_loop(p)

def within_first_three(phase,seen_scarecrow,first_only=False):
    # Rat practice resumes between two Scarecrow blocks. LiveSplit keeps
    # timing that interval as Scarecrow until Forest Training begins.
    from recorder.ls_splits import INDEX
    index=INDEX.get(int(phase),-1)
    return index==1 or (index==0 and not (first_only and seen_scarecrow))

def campaign(g,a,limit=None,through=None):
    import live_policy
    stalled=0;final_failures=0
    seen_scarecrow=False
    if through is not None and through not in ('three','first'):raise ValueError(through)
    for i in range(4000):
        n=stats(a)['loop']
        before=signature(a)
        g.check()
        p=check_plan(live_policy.decide(a))
        p['phase']=str(p['phase'])
        if through:
            if not within_first_three(p['phase'],seen_scarecrow,through=='first'):
                if not seen_scarecrow or not i:raise Stop('Scarecrow phase skipped')
                g.events('test_end',status='Scarecrow complete',loops=i,through=through,
                         next_phase=p['phase'],next_kind=p['kind'],at_ns=last_result)
                g.wait(2)
                return through
            if int(p['phase'])==3:seen_scarecrow=True
            g.preview_allowed=lambda candidate:within_first_three(candidate['phase'],seen_scarecrow,through=='first')
        g.events('phase',phase=p['phase'],action=p['action'],loop=n+1)
        g.events('decision',loop=n+1,seconds=p['seconds'],reason=p.get('reason',''),route=p['keys'],checkpoints=p.get('checkpoints',[]))
        g.pending=None
        a=g.edit(a,p['keys'])
        if stats(a)['loop']!=n or active(a)!=p['keys'] or signature(a)!=before:
            raise Stop('Input verification failed')
        if any(a['ButtonData'].get(x) for x in ('AutoLoop','RepeatLast')):
            raise Stop('An automatic toggle is on')
        start=time.perf_counter()
        if g.run_loop(p,a if limit is None or i+1<limit else None):return 'ending3'
        took=time.perf_counter()-start
        g.idle()
        a=g.snapshot()
        if stats(a)['loop']!=n+1:raise Stop('Loop counter did not advance exactly once')
        if g.pending is not None:
            valid=g.pending==active(a)
            if not valid:g.period=max(.031,min(.065,g.period*1.25))
            else:g.period=max(g.min_period,g.period*.95)
            g.events('preview_check',ok=valid,actual=len(active(a)),expected=len(g.pending))
            if not valid:g.events('status',status='Rechecking list against actual gains')
        elif active(a)!=p['keys']:raise Stop('Unexpected list after GO')
        g.events('result',loop=n+1,seconds=took,projected=p['seconds'])
        last_result=time.perf_counter_ns()
        stalled=stalled+1 if before==signature(a) else 0
        if stalled>=3:raise Stop('Three loops without permanent progress')
        if p.get('final'):
            mark(g.events.folder,'final-attempt-%02d'%final_failures,g.frame())
            final_failures+=1
            if final_failures>=2:raise Stop('Two final attempts returned to game')
        if limit is not None and i+1>=limit:
            recording=getattr(g,'record',True)
            g.events('test_end',status='Recording test complete' if recording else 'Timing test complete',loops=i+1)
            g.wait(2)
            return 'demo'
    raise Stop('Loop count safety limit')
