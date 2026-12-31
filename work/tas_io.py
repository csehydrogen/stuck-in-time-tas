"""Foreground-only Loop Odyssey input and visual observations.
This module is passive until a caller explicitly starts the live runner.
It never opens the process for write, reads its memory or edits any game file."""
import time,re,json,sys,os,zlib,ctypes as c
from ctypes import wintypes as wt
from pathlib import Path
from tas_regions import grab_regions,grab_window_regions,REGIONS
from tas_ui import normalize,match,state,third_ending
from pilotcheck import DEFAULT,read_snapshot,route
from tas_displays import target
ROOT=Path(__file__).resolve().parent
from recorder.install_paths import GAME as EXE
def level(x):return int((90.25+x/7.5)**.5-9.5+1e-8)
def stats(a):
    p=a['PlayerData'];skills=a['SkillsData']['Skills']
    el={(int(e['X']),int(e['Y'])):e for e in a['ElementData']}
    return dict(loop=int(a['StatsData']['LoopCounter']),rodent=int(skills['RodentAffinity']['Lvl']),
       critter=int(skills['CritterAffinity']['Lvl']),beast=int(skills['BeastAffinity']['Lvl']),villager=int(skills['VillagerAffinity']['Lvl']),
       rat_f=level(el[(62,50)]['FXp']),necro_s=level(el[(88,78)]['SXp']),mana_kill=int(skills['ManaKill']['Lvl']),
       body=int(p['Body']),spirit=int(p['Spirit']),heart=int(p['Heart']),hp=round(p['CurrentHealth'],2))
def active(a):
    out,count,unknown=route(a['ActionListData'])
    if unknown or len(out)>150000:raise ValueError('Unexpected action group')
    return out
def changes(old,new):
    if not re.fullmatch('[WASDTER]{1,150000}',new):raise ValueError('Invalid route')
    groups=list(re.finditer(r'(.)\1*',old))
    n=0;keep=0
    for g in groups:
        if new[g.start():g.end()]!=g[0]:break
        n+=1;keep=g.end()
    # Undo removes a whole group. A matching shorter last group can be extended.
    steps=[('BACK',False)]*(len(groups)-n)
    for g in re.finditer(r'(.)\1*',new[keep:]):
        tens,ones=divmod(len(g[0]),10)
        steps.extend([(g[1],True)]*tens);steps.extend([(g[1],False)]*ones)
    return steps
def apply_fake(old,steps):
    for k,shift in steps:
        if k=='BACK':old=old.rstrip(old[-1])
        else:old+=k*(10 if shift else 1)
    return old
class Events:
    def __init__(self,folder):
        self.folder=folder;self.f=(folder/'tas.jsonl').open('x',encoding='utf8',buffering=1)
    def __call__(self,event,**kw):
        self.f.write(json.dumps(dict(qpc_ns=kw.pop('at_ns',time.perf_counter_ns()),event=event,**kw),ensure_ascii=False)+'\n')
        if event in ('status','phase','error','finish'):print(time.strftime('%H:%M:%S'),event,kw,flush=True)
    def close(self):self.f.close()
KEYS={k:ord(k) for k in 'WASDTEROF'}
KEYS.update(BACK=8,SPACE=32,SHIFT=16)
class Stop(RuntimeError):pass
class Game:
    def __init__(self,events,record=True,period=.020):
        if sys.platform!='win32':raise Stop('Windows required')
        self.events=events;self.u=c.WinDLL('user32');self.k=c.WinDLL('kernel32');self.period=self.min_period=period;self.good_steps=0
        self.u.GetForegroundWindow.restype=wt.HWND
        self.u.WindowFromPoint.argtypes=[wt.POINT];self.u.WindowFromPoint.restype=wt.HWND
        self.k.OpenProcess.restype=wt.HANDLE
        self.k.QueryFullProcessImageNameW.argtypes=[wt.HANDLE,wt.DWORD,wt.LPWSTR,c.POINTER(wt.DWORD)]
        self.k.CloseHandle.argtypes=[wt.HANDLE]
        self.record=record;self.held=set();self.left=False;self.h=None;self.saved=None;self.alarm=time.monotonic()
        self.progress=-1;self.pulse=time.monotonic()
        self.display=None
        try:self.u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
        except Exception:self.u.SetProcessDPIAware()
    def attach(self,seconds=60):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            h=self.u.GetForegroundWindow()
            if self.u.GetAsyncKeyState(0x76)&32768:raise Stop('F7 stop')
            if h:
                pid=wt.DWORD()
                self.u.GetWindowThreadProcessId(wt.HWND(h),c.byref(pid))
                handle=self.k.OpenProcess(0x1000,0,pid)
                if handle:
                    buf=c.create_unicode_buffer(32768);n=wt.DWORD(len(buf))
                    try:ok=self.k.QueryFullProcessImageNameW(handle,0,buf,c.byref(n))
                    finally:self.k.CloseHandle(handle)
                    if ok and Path(buf.value).resolve()==EXE.resolve():
                        self.h=h;self.pid=pid.value;return
            time.sleep(.1)
        raise Stop('Game not in foreground')
    def _require_focus(self):
        if self.u.GetForegroundWindow()!=self.h:raise Stop('Game lost focus')
        if any(self.u.GetAsyncKeyState(k)&32768 for k in [27,118,17,18,91,92]+([] if 'SHIFT' in self.held else [16])):raise Stop('Stop or modifier key')
    def check(self):
        self._require_focus()
        if time.monotonic()>=self.alarm:
            self.alarm=time.monotonic()+1
            if self.display:self._validated_box(check_monitor=True)
            if self.record:
                d=self.events.folder
                if (d/'stop').exists() or any((d/p).exists() for p in ['capture.mkv','capture.partial.mkv']):raise Stop('Recording has stopped')
                f=d/'video.progress'
                n=f.stat().st_size if f.exists() else 0
                if n!=self.progress:self.pulse=time.monotonic();self.progress=n
                elif time.monotonic()-self.pulse>15:raise Stop('No video heartbeat')
                if (d/'events.jsonl').exists():
                    with (d/'events.jsonl').open('rb') as z:
                        z.seek(max(0,z.seek(0,2)-3000));tail=z.read().replace(b' ',b'')
                    if any(s in tail for s in (b'"event":"error"',b'"event":"stopped"')):raise Stop('Recorder error')
    def wait(self,t):
        end=time.perf_counter()+t
        while True:
            self.check()
            left=end-time.perf_counter()
            if left<=0:return
            time.sleep(min(.025,left))
    def _client_bounds(self):
        r=wt.RECT();p=wt.POINT();h=wt.HWND(self.h)
        if not self.u.GetClientRect(h,c.byref(r)) or not self.u.ClientToScreen(h,c.byref(p)):return None
        return p.x,p.y,r.right,r.bottom
    def _validated_box(self,check_monitor=False):
        box=self._client_bounds()
        if self.display:
            try:changed=check_monitor and target()!=self.display
            except (RuntimeError,OSError):changed=True
            if box!=self.display or changed:
                return self._display_changed(box)
        if not box:raise Stop('No game bounds')
        _,_,w,ht=box
        # A portrait primary starts the game's title in a 1080 by 607 window.
        # menu() still requires QHD on the selected screen before any run.
        small_title=not self.display and (w,ht) in ((1080,607),(1080,608))
        if not small_title and (w<1100 or ht<615 or abs(w/ht-16/9)>.035):raise Stop('Unexpected game aspect: '+str(box))
        return box
    def _display_changed(self,box):
        raise Stop(f'Game area changed from {self.display} to {box}')
    def box(self):
        self.check()
        return self._validated_box()
    def frame(self,kind='client'):
        for attempt in range(3):
            box=self.box()
            window=kind!='client' and getattr(self,'window_capture',False)
            started=time.perf_counter_ns()
            try:
                if window:im,pixels=grab_window_regions(self.h,box,kind)
                else:im,pixels=grab_regions(box,kind)
            except OSError:
                if attempt==2:raise
                self.wait(.1)
                continue
            elapsed=(time.perf_counter_ns()-started)/1e6
            if self.box()==box:break
        else:raise Stop('Window kept moving during capture')
        if kind!='client':
            self.events('region_read',kind=kind,pixels=pixels,rects=len(REGIONS[kind]),
                        source='window' if window else 'desktop',elapsed_ms=round(elapsed,3))
        return im
    def move(self,x,y):
        l,t,w,h=self.box();px,py=l+round(x*w/1280),t+round(y*h/720)
        if self.u.WindowFromPoint(wt.POINT(px,py))!=self.h:raise Stop('Window covered')
        if not self.u.SetCursorPos(px,py):raise Stop('Mouse not available')
        self.events('move',x=x,y=y)
    def click(self,x,y,hold=.042,start=False):
        if (x,y) not in [(640,172),(565,457),(641,347),(641,498),(1194,641),(735,563),(643,551)]:raise Stop('Unknown button')
        self.move(x,y);self.wait(.045)
        if start:self.events('start')
        self.left=True
        try:
            self.u.mouse_event(2,0,0,0,0); self.events('mouse',x=x,y=y,down=True);self.wait(hold)
        finally:
            self.u.mouse_event(4,0,0,0,0);self.left=False;self.events('mouse',x=x,y=y,down=False)
        self.wait(.052)
    def move_to_display(self,dest):
        # Win+Shift+arrow is Windows' normal Move to monitor shortcut.
        if self.box()[:2]==dest[:2]:return
        l,t,w,h=self.box()
        if dest[0]<=l+w/2<dest[0]+dest[2] and dest[1]<=t+h/2<dest[1]+dest[3]:return
        self.check()
        arrow='LEFT' if dest[0]<l else 'RIGHT'
        down=[]
        try:
            for key,vk in [('WIN',91),('SHIFT',16),(arrow,37 if arrow=='LEFT' else 39)]:
                if self.u.GetForegroundWindow()!=self.h:raise Stop('Focus changed')
                self.u.keybd_event(vk,self.u.MapVirtualKeyW(vk,0),int(vk!=16),0)
                down.append((key,vk));self.events('key',key=key,down=True)
                time.sleep(.03)
        finally:
            for key,vk in reversed(down):
                self.u.keybd_event(vk,self.u.MapVirtualKeyW(vk,0),2+int(vk!=16),0)
                self.events('key',key=key,down=False)
        time.sleep(.3)
        l,t,w,h=self.box()
        if not (dest[0]<=l+w/2<dest[0]+dest[2] and dest[1]<=t+h/2<dest[1]+dest[3]):raise Stop('Could not move to the QHD monitor')
    def key(self,k,down):
        if down:self.check()
        code=KEYS[k]
        if down:self.held.add(k)
        else:self.held.discard(k)
        self.u.keybd_event(code,self.u.MapVirtualKeyW(code,0),0 if down else 2,0)
        self.events('key',key=k,down=down)
    def release(self):
        for k in list(self.held):self.key(k,False)
        if self.left:self.u.mouse_event(4,0,0,0,0);self.left=False
    def tap(self,k,wait=.034):
        self.key(k,True)
        try:self.wait(wait)
        finally:self.key(k,False)
    def enter(self,steps):
        # The game handles actions on key-up, but Backspace on key-down.
        # Distinct adjacent keys can share a frame. Same-key edges cannot.
        per=self.period
        try:
            shift=False
            for i,(key,ten) in enumerate(steps):
                if ten!=shift:
                    if shift:self.wait(per)
                    self.key('SHIFT',ten);shift=ten
                self.tap(key,per)
                if i+1<len(steps):
                    nxt=steps[i+1]
                    if key==nxt[0] or key=='BACK' or nxt[1]!=ten:self.wait(per)
            self.wait(per)
        finally:self.release()
    def wait_screen(self,goal,timeout=7):
        until=time.monotonic()+timeout
        previous={'story2':'story1','story3':'story2','tutorial':'story3'}.get(goal)
        stable_since=None
        attempts=0
        current=None
        while time.monotonic()<until:
            im=self.frame('title')
            current=match(im)
            if current==goal:return im
            # A click during the opening fade can be ignored. Retry only the
            # story Next button while the same known page remains visible.
            if previous is not None and current==previous and attempts<2:
                if stable_since is None:stable_since=time.monotonic()
                elif time.monotonic()-stable_since>=1.25:
                    attempts+=1
                    self.events('story_retry',page=previous,attempt=attempts)
                    self.click(1194,641,hold=.085)
                    stable_since=None
            else:stable_since=None
            self.wait(.045)
        raise Stop(f'Missing screen {goal}, last seen {current}')
    def idle(self):
        if state(self.frame())!='ready':raise Stop('GO not ready, menu open or auto/repeat/pause enabled')
    def snapshot(self):
        # Saving can rotate the current file to the previous slot. An exists()
        # test cannot guarantee that a subsequent stat/open will still work.
        last=getattr(self,'last_save_ns',0)
        limit=time.monotonic()+5
        while True:
            try:
                before=max(last,DEFAULT.stat().st_mtime_ns)
                break
            except FileNotFoundError:
                if not last:  # The very first O in a new game can create it.
                    before=0
                    break
            except PermissionError:
                pass
            if time.monotonic()>=limit:raise Stop('Save unavailable before O')
            self.wait(.018)
        self.tap('O')
        limit=time.monotonic()+5
        retries=0
        while time.monotonic()<limit:
            self.wait(.018)
            try:
                if DEFAULT.stat().st_mtime_ns<=before:continue
                a,ns,_=read_snapshot(DEFAULT)
            except (FileNotFoundError,PermissionError,ValueError,zlib.error):
                # Keep polling this one O until a stable, complete save appears.
                retries+=1
                continue
            if ns<=before:continue
            if a['ButtonData'].get('AutoLoop') or a['ButtonData'].get('RepeatLast'):raise Stop('AutoLoop or Repeat Last enabled')
            if retries:self.events('save_recovered',retries=retries)
            self.last_save_ns=ns
            self.events('stats',**stats(a));self.saved=a;return a
        raise Stop('Missing fresh in-game save')
    def edit(self,a,keys):
        self.move(710,16);self.idle()
        retry=0
        for chunk in range(1024):
            old=active(a)
            steps=changes(old,keys)[:400]
            if not steps:return a
            expected=apply_fake(old,steps)
            self.events('input',groups=len(steps),pass_no=retry+1,period_ms=self.period*1000)
            self.enter(steps)
            self.wait(.032);self.idle();a=self.snapshot()
            actual=active(a)
            if actual==expected:
                retry=0
                self.good_steps+=len(steps)
                if self.good_steps>=750:
                    self.period=max(self.min_period,self.period*.86)
                    self.good_steps=0
                if actual==keys:return a
                continue
            retry+=1
            if retry>=4:break
            self.good_steps=0
            self.period=max(.037,min(.078,self.period*1.5))
            self.events('status',status='Input mismatch, retrying at %.0f ms'%(self.period*1000))
        raise Stop('Action list mismatch')
    def play(self,plan):
        self.idle();start=time.perf_counter()
        self.events('play');self.tap('SPACE')
        busy=False; lost=None;last_marker=0;end_first=None;end_count=0
        timeout=max(150,3*plan['seconds']+60)
        while time.perf_counter()-start<timeout:
            self.wait(.022 if not busy else .042)
            im=self.frame(); q=state(im);tm=time.perf_counter()
            if q=='busy':busy=True
            if q=='ready' and busy and end_count==0:
                if state(self.frame())=='ready':return False
            if q not in ('ready','busy'):
                if lost is None:lost=tm;end_first=time.perf_counter_ns()
                if not plan.get('final') and tm-lost>1.25:raise Stop('Unexpected screen while playing')
            elif not end_count:lost=None;end_first=None
            if plan.get('final') and busy and tm-last_marker>.3 and (lost or tm-start>plan['seconds']*.7):
                last_marker=tm
                if third_ending(im):
                    if not end_first:end_first=time.perf_counter_ns()
                    end_count+=1
                    if end_count>=2:
                        self.events('finish',at_ns=end_first,verified_ns=time.perf_counter_ns())
                        self.wait(20);return True
                else:end_count=0
                if lost and tm-lost>24:raise Stop('Ending marker not verified')
            if not busy and tm-start>4:raise Stop('Launch not observed')
        raise Stop('Route timeout')
