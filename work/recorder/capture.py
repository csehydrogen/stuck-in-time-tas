"""Record one installed Loop Odyssey window with cursor and only its process audio.

Windows 11, Python 3.10+, FFmpeg gfxcapture + NVENC, x64 .NET Framework.
No launch, input simulation, settings changes, monitor capture or mic/system audio.
"""
import argparse
import csv
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess as sp
import sys
import time
if __package__:
    from . import recordguard as rg
else:
    import recordguard as rg

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
if __package__:
    from .install_paths import GAME
else:
    from install_paths import GAME
FF = next((ROOT.parent/"recordlab_deps"/"imageio_ffmpeg"/"binaries").glob("ffmpeg-*.exe"))
AUDIO = ROOT/"ProcessAudio.exe"
HIDDEN = sp.CREATE_NO_WINDOW
SAMPLE_RATE = 48000
WIDTH,HEIGHT=2560,1440
NOISE_FLOOR=3


class _JobLimits(C.Structure):
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, Windows x64.
    _fields_ = [("times", C.c_int64 * 2), ("flags", W.DWORD),
                ("working_sets", C.c_size_t * 2), ("process_count", W.DWORD),
                ("affinity", C.c_size_t), ("priority", W.DWORD), ("scheduling", W.DWORD),
                ("io", C.c_uint64 * 6), ("memory", C.c_size_t * 4)]


class _RecordingJob:
    """Only the supervisor and its descendants enter this job, never the game."""
    def __init__(self):
        self.handle = None
        k = self.k = C.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = W.HANDLE
        self.handle = k.CreateJobObjectW(None, None)
        if not self.handle:
            raise C.WinError(C.get_last_error())
        limits = _JobLimits()
        limits.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not k.SetInformationJobObject(W.HANDLE(self.handle), 9, C.byref(limits), C.sizeof(limits)):
            error = C.WinError(C.get_last_error())
            self.close()
            raise error

    def attach(self, child):
        if not self.k.AssignProcessToJobObject(W.HANDLE(self.handle), W.HANDLE(int(child._handle))):
            raise C.WinError(C.get_last_error())

    def close(self):
        if self.handle:
            self.k.CloseHandle(W.HANDLE(self.handle))
            self.handle = None

    __del__ = close


def build():
    source = AUDIO.with_suffix(".cs")
    if not AUDIO.exists() or AUDIO.stat().st_mtime_ns < source.stat().st_mtime_ns:
        csc = Path(os.environ["WINDIR"])/"Microsoft.NET"/"Framework64"/"v4.0.30319"/"csc.exe"
        sp.run([csc, "/nologo", "/platform:x64", "/optimize+", "/out:"+str(AUDIO), source],
               cwd=ROOT, check=True, creationflags=HIDDEN)


def clock_pair():
    q = time.perf_counter_ns()
    w = time.time_ns()
    return {"wall_ns": w, "qpc_ns": (time.perf_counter_ns()+q)//2}


def event(d, name, **kw):
    data = dict(event=name, **clock_pair(), **kw)
    text = json.dumps(data, ensure_ascii=True)
    with (d/"events.jsonl").open("a", encoding="utf8") as out:
        out.write(text+"\n")
    rg.console(text, flush=True)
    return data


def read_events(d):
    return [json.loads(line) for line in (d/"events.jsonl").read_text().splitlines() if line]


def owner(hwnd, pid):
    # Guard against unrelated windows or recycled IDs at startup and during play.
    u, k = C.windll.user32, C.windll.kernel32
    p = W.DWORD()
    if not hwnd or not u.GetWindowThreadProcessId(W.HWND(hwnd), C.byref(p)) or p.value != pid:
        return False
    k.OpenProcess.restype = W.HANDLE
    handle = k.OpenProcess(0x1000, False, p)
    if not handle:
        return False
    try:
        s = C.create_unicode_buffer(4096)
        n = W.DWORD(len(s))
        return bool(k.QueryFullProcessImageNameW(W.HANDLE(handle), 0, s, C.byref(n))
                    and Path(s.value) == GAME)
    finally:
        k.CloseHandle(W.HANDLE(handle))


def find_window(pid):
    u = C.windll.user32
    windows = []

    @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def check(h, _):
        p = W.DWORD()
        u.GetWindowThreadProcessId(W.HWND(h), C.byref(p))
        if p.value == pid and u.IsWindowVisible(W.HWND(h)) and not u.IsIconic(W.HWND(h)):
            rect = W.RECT()
            if u.GetClientRect(W.HWND(h), C.byref(rect)) and rect.right >= 320 and rect.bottom >= 180:
                windows.append((rect.right*rect.bottom, h, rect.right, rect.bottom))
        return True

    u.EnumWindows(check, 0)
    if windows:
        _, hwnd, width, height = max(windows)
        if owner(hwnd, pid):
            return hwnd, width, height
    return None


def video_args(hwnd, seconds, cap_fps, synthetic, width=WIDTH):
    height=width*9//16
    if synthetic:
        source = (f"testsrc2=size={width}x{height}:rate=60,"
                  "drawbox=x=0:y=0:w=256:h=256:color=white:t=fill:enable='eq(mod(n,60),30)',"
                  "realtime,format=bgra,hwupload")
    else:
        if not hwnd:
            raise ValueError("No verified game HWND")
        source = (f"gfxcapture=hwnd={hwnd}:capture_cursor=1:capture_border=0:"
                  f"max_framerate={cap_fps}:width={width}:height={height}:resize_mode=scale_aspect")
    # WGC PTS is relative to the first frame. Sample wallclock minus PTS during
    # startup to estimate its time without counting encoder buffering as capture lag.
    filt = (source + ",setpts='PTS-STARTPTS+if(lt(N,1200)*eq(mod(N,12),0),"
            "0*print(RTCTIME-(PTS-STARTPTS)*TB*1000000),0)',"
            "setparams=range=tv:colorspace=smpte170m:color_primaries=bt709:color_trc=bt709[v]")
    return [FF, "-hide_banner", "-n", "-nostats", "-stats_period", "1", "-progress", "video.progress",
            "-init_hw_device", "d3d11va=dx:0", "-filter_hw_device", "dx",
            "-filter_complex", filt, "-map", "[v]", "-an", *(["-t",str(seconds)] if seconds else []),
            "-c:v", "h264_nvenc", "-profile:v", "high", "-preset", "p4", "-rc", "vbr",
            "-cq", "17", "-b:v", "3600k", "-maxrate", str(rg.VIDEO_MAX), "-bufsize", str(4*rg.VIDEO_MAX),
            "-g", "120", "-fps_mode", "cfr", "-r", "60", "-f", "matroska", "video.mkv"]


def sync(d):
    events = read_events(d)
    ref = next(e for e in events if e["event"] == "video_starting")
    # Read only ffmpeg's first 64 KiB, bounded even for long sessions.
    with (d/"video.log").open("rb") as f:
        header=f.read(65536)
        values = re.findall(rb"\[Eval @ [^]]+\]\s*(\d{16,17}\.\d+)", header)
    dims=re.search(rb"\b(1920|2560)x(1080|1440)\b",header)
    width,height=tuple(map(int,dims.groups())) if dims else (WIDTH,HEIGHT)
    if not values:
        raise ValueError("Missing first-frame timestamp in video.log")
    wall_times = [round(float(x)*1000) for x in values]
    # Reject samples inconsistent with the launch clock. The lowest remaining
    # latency avoids startup jitter. Absolute capture delay is still an estimate.
    usable = [n for n in wall_times if ref["wall_ns"]-100_000_000 <= n <= ref["wall_ns"]+120_000_000_000]
    if not usable:
        raise ValueError("Video sample times outside startup interval")
    first = min(usable)
    origin = first + ref["qpc_ns"]-ref["wall_ns"]
    peak=0
    row=None
    with (d/"audio.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if r.get("now100ns") and r["now100ns"].isdigit():
                row=r
                peak=max(peak,int(r["peak"]))
    if not row or int(row["origin100ns"]) <= 0 or not (d/"audio.s16").stat().st_size:
        raise ValueError("No process audio packets captured. No global audio fallback.")
    audio_zero = int(row["origin100ns"])*100
    offset = round((audio_zero-origin)*SAMPLE_RATE/1e9)
    data = {
        "video_zero_qpc_ns": origin, "video_zero_wall_ns": first, "audio_zero_qpc_ns": audio_zero,
        "audio_delay_samples": offset, "audio_delay_sec": offset/SAMPLE_RATE,
        "clock_samples": len(usable), "clock_median_minus_min_ms": (statistics.median(usable)-first)/1e6,
        "video_fps": 60, "sample_rate": SAMPLE_RATE,"video_width":width,"video_height":height,
        "audio_above_floor":peak>NOISE_FLOOR,
        "peak_pcm": peak,
        "audio_summary": {k: int(v) for k,v in row.items()},
        "note": "capture.mkv is already aligned. Overlay seconds = (event qpc_ns - video_zero_qpc_ns) / 1e9."
    }
    progress=d/"video.progress"
    if progress.is_file():
        with progress.open("rb") as f:
            f.seek(max(0,progress.stat().st_size-1024))
            tail=f.read().decode("ascii",errors="replace")
        frames=re.findall(r"(?m)^frame=(\d+)",tail)
        if frames and tail.strip().endswith("progress=end"):
            data["video_frames"]=int(frames[-1])
            data["duration_sec"]=int(frames[-1])/60
    rg.write_json(d/"sync.json",data)
    return data


def mux(d):
    data = sync(d)
    offset = data["audio_delay_samples"]
    path = d/"capture.mkv"
    if path.exists():
        raise FileExistsError(path)
    rg.ensure_space(d,rg.RESERVE+int(1.03*(rg.size(d/"audio.s16")+rg.size(d/"video.mkv"))))
    # Lossless audio has no AAC encoder delay. Keep both original streams for recovery.
    af = (f"adelay={offset}S:all=1" if offset >= 0 else
          f"atrim=start_sample={-offset},asetpts=PTS-STARTPTS")
    if data.get("video_frames"):
        end_sample=data["video_frames"]*(SAMPLE_RATE//60)
        af += f",apad=whole_len={end_sample},atrim=end_sample={end_sample}"
        duration_options=[]
    else:
        af += ",apad"
        duration_options=["-shortest"]
    if -offset >= (d/"audio.s16").stat().st_size//4:
        raise ValueError("No overlap between captured audio and video")
    event(d,"mux_start", delay_samples=offset, peak=data["peak_pcm"])
    if not data["audio_above_floor"]:
        event(d,"warning", reason="Process audio was silent or only quantization noise. See session.csv")
    with (d/"mux.log").open("wb") as log:
        proc=sp.Popen([FF, "-hide_banner", "-nostdin", "-y", "-nostats", "-progress", "mux.progress",
                "-i", "video.mkv", "-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", "2",
                "-i", "audio.s16", "-map", "0:v:0", "-map", "1:a:0", "-af", af,
                "-c:v", "copy", "-c:a", "flac", "-compression_level", "3", *duration_options,
                "-f", "matroska", "capture.partial.mkv"],
               stdout=log, stderr=log, stdin=sp.DEVNULL, cwd=d, creationflags=HIDDEN)
        with rg.guard(proc,d,"mux.progress","capture.partial.mkv"):
            if proc.wait():
                raise RuntimeError("Mux failed, see "+str(d/"mux.log"))
    counts=re.findall(r"(?m)^frame=(\d+)",rg.tail(d/"mux.progress"))
    if counts:
        recovered=int(counts[-1])
        if data.get("video_frames")!=recovered:
            event(d,"warning",reason="Using the remuxed video frame count",frames=recovered)
            data["video_frames"]=recovered
            data["duration_sec"]=recovered/60
            data["recovered"]=True
            rg.write_json(d/"sync.json",data)
    (d/"capture.partial.mkv").rename(path)
    event(d,"finished", path=str(path), size=path.stat().st_size)


def shutdown(p, video=False):
    if p is None or p.poll() is not None:
        return
    if video:
        try:
            p.stdin.write(b"q\n")
            p.stdin.flush()
        except OSError:
            pass
    try:
        p.wait(timeout=10)
    except sp.TimeoutExpired:
        p.terminate()
        p.wait(timeout=5)


def _spawn(d, args, managed=False):
    RUNS.mkdir(exist_ok=True)
    if d.exists():
        raise FileExistsError(d)
    log=RUNS/(args.tag+".launch.log")
    python=Path(sys.executable)
    if python.name.lower()=="pythonw.exe" and python.with_name("python.exe").exists():
        python=python.with_name("python.exe")
    cmd=[python, "-B", str(Path(__file__).resolve()), "record",args.tag,
         "--wait",str(args.wait),"--seconds",str(args.seconds),"--capture-fps",str(args.capture_fps),
         "--width",str(args.width)]
    if managed:
        cmd.append("--managed")
    with log.open("xb") as out:
        return sp.Popen(cmd,cwd=ROOT,stdin=sp.PIPE if managed else sp.DEVNULL,stdout=out,
                        stderr=sp.STDOUT,close_fds=True,creationflags=HIDDEN|sp.CREATE_NEW_PROCESS_GROUP)


def launch(d, args):
    """Start a hidden supervisor, returning as soon as the process watcher is armed."""
    watcher=_spawn(d,args)
    log=RUNS/(args.tag+".launch.log")
    for _ in range(200):
        if watcher.poll() is not None:
            raise RuntimeError("Supervisor exited. See "+str(log))
        try:
            first=next((row for row in read_events(d) if row["event"]=="armed"),None)
            if first:
                rg.console(json.dumps(dict(first,supervisor_pid=watcher.pid,directory=str(d))),flush=True)
                return
        except (IndexError,OSError,ValueError):
            pass
        time.sleep(.05)
    if d.exists():
        (d/"stop").touch()
    raise TimeoutError("No armed event. See "+str(log))


def ready(d, pid, hwnd):
    progress=d/"video.progress"
    if not progress.exists() or not (d/"audio.csv").exists():
        return False
    with progress.open("rb") as f:
        first=re.search(rb"(?m)^frame=([1-9]\d*)",f.read(4096))
    if not first:
        return False
    try:
        info=sync(d)
    except (OSError,ValueError,KeyError):
        return False
    item=event(d,"ready",pid=pid,hwnd=hwnd,frames=int(first.group(1)),video_zero_qpc_ns=info["video_zero_qpc_ns"],
               video_zero_wall_ns=info["video_zero_wall_ns"], audio_packets=True,
               peak=info["peak_pcm"], audio_above_floor=info["audio_above_floor"],provisional_clock=True)
    rg.write_json(d/"ready.json",item)
    return True


def _watch_audio(d, log):
    return sp.Popen([AUDIO,"wait"], cwd=d, stdin=sp.DEVNULL, stdout=log, stderr=log, creationflags=HIDDEN)


def record(d, args):
    if not GAME.exists():
        raise FileNotFoundError(GAME)
    rg.ensure_space(d,rg.RESERVE+2*rg.GB)
    if args.seconds and shutil.disk_usage(d).free<rg.plan_bytes(args.seconds):
        event(d,"warning",reason="Full duration may exceed space at peak bitrates. Monitoring actual bytes.")
    stop = d/"stop"
    audio = video = None
    pid = None
    cause = "unknown"
    with (d/"audio.log").open("xb") as a, (d/"video.log").open("xb") as v:
        try:
            audio = _watch_audio(d,a)
            armed=event(d, "armed", wait_seconds=args.wait, supervisor_pid=os.getpid())
            rg.write_json(d/"armed.json",armed)
            timeout = time.monotonic()+args.wait
            handoffs = 0
            while True:
                if stop.exists():
                    cause="cancelled"
                    event(d, "cancelled")
                    return
                if time.monotonic()>timeout:
                    raise TimeoutError("Game launch wait exceeded")
                if audio.poll() is not None:
                    # A short-lived Steam bootstrap PID can exit before a window
                    # appears. Retry only before video and only on a known exit.
                    exited = audio.returncode==0 or "Game exited during activation" in rg.tail(d/"audio.log")
                    if exited and (d/"game.pid").is_file() and handoffs<2 and not stop.exists():
                        handoffs+=1
                        event(d,"launch_handoff",attempt=handoffs,pid=pid)
                        for filename in ("game.pid","audio.s16","audio.csv","session.csv"):
                            src=d/filename
                            if src.is_file():
                                src.rename(d/f"bootstrap{handoffs}.{filename}")
                        pid=None
                        audio=_watch_audio(d,a)
                        continue
                    raise RuntimeError("Audio startup failed or game exited. See audio.log")
                if not pid:
                    try:
                        pid = int((d/"game.pid").read_text())
                        event(d, "process", pid=pid)
                    except (OSError,ValueError):
                        time.sleep(.025)
                        continue
                window = find_window(pid)
                if window:
                    break
                time.sleep(.025)
            hwnd, width, height = window
            if not owner(hwnd,pid):
                raise RuntimeError("Game process changed at capture startup")
            event(d,"video_starting", pid=pid, hwnd=hwnd, width=width, height=height,
                  seconds=args.seconds,capture_fps=args.capture_fps,output_width=args.width)
            video = sp.Popen(video_args(hwnd,args.seconds,args.capture_fps,False,args.width), cwd=d,
                             stdin=sp.PIPE,stdout=v,stderr=v,creationflags=HIDDEN)
            start = check = time.monotonic()
            clock_written = False
            first_ready = False
            last_video=last_audio=start
            video_bytes=audio_bytes=0
            zero=None
            while True:
                now = time.monotonic()
                if stop.exists():
                    cause="requested"
                    break
                if not owner(hwnd,pid):
                    cause="window_closed"
                    break
                if audio.poll() is not None:
                    cause=("requested" if stop.exists() else "process_end") if audio.returncode==0 else "audio_failed"
                    break
                if video.poll() is not None:
                    cause="video_end" if video.returncode == 0 else "video_failed"
                    break
                if args.seconds and now-start>args.seconds+3:
                    cause="time_limit"
                    break
                if not first_ready:
                    first_ready=ready(d,pid,hwnd)
                if now>=check:
                    check=now+5
                    available=shutil.disk_usage(d).free
                    elapsed=now-start
                    size=rg.size(d/"video.mkv")+rg.size(d/"audio.s16")
                    required=int(size*1.03)+rg.export_bytes(elapsed)+rg.RESERVE
                    current_video=rg.size(d/"video.progress")
                    current_audio=rg.size(d/"audio.csv")
                    if current_video>video_bytes:
                        last_video=now
                        video_bytes=current_video
                    if current_audio>audio_bytes:
                        last_audio=now
                        audio_bytes=current_audio
                    health=dict(**clock_pair(),elapsed_sec=round(elapsed,3),raw_bytes=size,
                        reserve_bytes=required,free_bytes=available,
                        video_stale_sec=round(now-last_video,3),audio_stale_sec=round(now-last_audio,3))
                    video_progress=rg.tail(d/"video.progress")
                    stamps=re.findall(r"(?m)^out_time_us=(\d+)",video_progress)
                    audio_lines=rg.tail(d/"audio.csv").splitlines()
                    if stamps:
                        health["video_seconds"]=int(stamps[-1])/1e6
                        if zero:
                            health["video_queue_sec"]=round((health["qpc_ns"]-zero)/1e9-health["video_seconds"],3)
                    if audio_lines:
                        for line in reversed(audio_lines):
                            row=line.split(",")
                            if len(row)==8 and all(w.isdigit() for w in row):
                                health["audio_peak"]=int(row[2])
                                health["audio_above_floor"]=int(row[2])>NOISE_FLOOR
                                health["audio_lag_ms"]=round((int(row[7])-int(row[0]))/10000-int(row[1])/48,3)
                                break
                    try:
                        rg.write_json(d/"health.json",health)
                    except PermissionError:
                        pass
                    if available < required:
                        cause="disk_reserve"
                        break
                    if now-last_video>35 or now-last_audio>35:
                        cause="missing_video" if now-last_video>35 else "missing_audio"
                        break
                    if now-start>15 and not clock_written:
                        try:
                            info=sync(d)
                            zero=info["video_zero_qpc_ns"]
                            event(d, "clock_ready", peak=info["peak_pcm"], video_zero_qpc_ns=info["video_zero_qpc_ns"])
                            if not info["audio_above_floor"]:
                                event(d,"warning",reason="No game audio above the noise floor yet. Check session.csv before starting the route.")
                            clock_written=True
                        except (OSError,ValueError,KeyError) as e:
                            event(d,"warning",reason=str(e))
                            if now-start>60:
                                cause="unusable_audio_or_video"
                                break
                time.sleep(.15)
        except KeyboardInterrupt:
            cause="interrupt"
        finally:
            try:
                stop.touch()
            finally:
                try:
                    shutdown(video,True)
                finally:
                    shutdown(audio)
            stopped=event(d,"stopped",cause=cause,video_rc=video.poll() if video else None,
                          audio_rc=audio.poll() if audio else None,pid=pid)
            # Publish only after both recording processes have released the game.
            # Closing the game any earlier can crash WGC during window teardown.
            rg.write_json(d/"stopped.json",stopped)
    if video:
        mux(d)
        if audio.returncode or video.returncode or cause in ("disk_reserve","unusable_audio_or_video","missing_video","missing_audio"):
            raise RuntimeError("Capture ended early. Inspect logs and recovered output")


class Session:
    """Supervise one recording, even from pythonw. Keep this object alive until finish().

    Start before game launch, then wait_ready() before New Game. In a finally block
    stop() before closing the game. The separate finish() waits for the lossless mux.
    Never use the detached CLI 'start' alongside a Session for the same game.
    """
    def __init__(self, tag, *, width=WIDTH, seconds=57600, wait=120, capture_fps=120):
        if not re.fullmatch("[A-Za-z0-9_-]{1,48}", tag):
            raise ValueError("Use a short unique tag")
        if width not in (1920,2560) or capture_fps not in (60,90,120,144):
            raise ValueError("Unsupported width or capture rate")
        if not isinstance(seconds,int) or not isinstance(wait,int) or seconds<0 or wait<1:
            raise ValueError("Duration and launch wait must be whole seconds")
        self.tag, self.width, self.seconds, self.wait = tag, width, seconds, wait
        self.capture_fps = capture_fps
        self.run = RUNS/tag
        self.log = RUNS/(tag+".launch.log")
        self.process = self.job = self.stopped = self.info = None
        self.require_sound = False

    def _read(self,name):
        try:
            return json.loads((self.run/name).read_text(encoding="utf8"))
        except (FileNotFoundError, PermissionError):
            return None

    def _abort(self):
        # If assignment failed the supervisor is still blocked on the handshake.
        if self.job:
            self.job.close()
        if self.process is not None and self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=5)

    def start(self,timeout=20):
        if self.job is not None:
            raise RuntimeError("Session already used")
        if not GAME.is_file() or not FF.is_file():
            raise FileNotFoundError("Missing installed game or FFmpeg")
        rg.ensure_space(ROOT,rg.plan_bytes(self.seconds) if self.seconds else rg.RESERVE+2*rg.GB)
        self.job = _RecordingJob()
        try:
            self.process = _spawn(self.run,self,managed=True)
            self.job.attach(self.process)
            with self.process.stdin as pipe:
                pipe.write(b"go\n")
            deadline = time.monotonic()+timeout
            while time.monotonic()<deadline:
                if self.process.poll() is not None:
                    raise RuntimeError(f"Recorder startup failed. See {self.log}")
                armed = self._read("armed.json")
                if armed and armed["supervisor_pid"]==self.process.pid:
                    return self.run
                time.sleep(.05)
            raise TimeoutError(f"Recorder did not arm. See {self.log}")
        except BaseException:
            self._abort()
            self.process = None
            raise

    def check(self):
        if self.process is None:
            raise RuntimeError("Session not started")
        if self.process.poll() is not None or (self.run/"stop").exists():
            cause=(self._read("stopped.json") or {}).get("cause","unexpected stop")
            raise RuntimeError(f"Recorder ended ({cause}). See {self.log}")
        health=self._read("health.json") or {}
        if health and (time.perf_counter_ns()-health["qpc_ns"]>60_000_000_000
                       or abs(health.get("video_queue_sec",0))>35
                       or abs(health.get("audio_lag_ms",0))>15000):
            raise RuntimeError(f"Recorder timing stalled. See {self.run/'health.json'}")
        return health

    def wait_ready(self,timeout=35,require_sound=True):
        self.require_sound=require_sound
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            self.check()
            item=self._read("ready.json")
            if item:
                if require_sound and not item["audio_above_floor"]:
                    # First encoded frame can precede the title music.
                    for row in rg.tail(self.run/"audio.csv",16384).splitlines():
                        fields=row.split(",")
                        if len(fields)==8 and all(f.isdigit() for f in fields):
                            item["peak"]=max(item["peak"],int(fields[2]))
                    item["audio_above_floor"]=item["peak"]>NOISE_FLOOR
                if not require_sound or item["audio_above_floor"]:
                    self.info=item
                    return item
            time.sleep(.1)
        if self._read("ready.json") and require_sound:
            raise TimeoutError(f"Game audio silent. Inspect {self.run/'session.csv'}")
        raise TimeoutError(f"No usable game video and audio. See {self.log}")

    def stop(self,timeout=35):
        if self.stopped:
            return self.stopped
        if self.process is None:
            return {"cause":"not_started","video_rc":None,"audio_rc":None}
        try:
            deadline=time.monotonic()+timeout
            (self.run/"stop").touch()
            while time.monotonic()<deadline:
                done=self.process.poll() is not None
                item=self._read("stopped.json")
                if item:
                    self.stopped=item
                    return item
                if done:
                    raise RuntimeError(f"Lost recorder before both streams closed. See {self.log}")
                time.sleep(.05)
            raise TimeoutError(f"Recorder did not drain, terminated recording job. See {self.log}")
        except BaseException:
            self._abort()
            raise

    def finish(self,timeout=3600):
        if self.process is None:
            raise RuntimeError("Session not started")
        if not self.stopped:
            self.stop()
        try:
            rc=self.process.wait(timeout=timeout)
        except sp.TimeoutExpired as exc:
            raise TimeoutError(f"Timed out waiting for mux. See {self.run/'mux.log'}") from exc
        finally:
            self.job.close()
        path=self.run/"capture.mkv"
        info=self._read("sync.json") or {}
        if (rc or self.stopped["cause"]!="requested" or self.stopped["video_rc"]!=0
            or self.stopped["audio_rc"]!=0 or not rg.size(path) or not info.get("video_frames")
            or (self.require_sound and not info.get("audio_above_floor"))):
            raise RuntimeError(f"Incomplete recording. See {self.log}")
        aligned=info["audio_summary"]["frames"]+info["audio_delay_samples"]
        if abs(aligned/SAMPLE_RATE-info["duration_sec"])>3:
            raise RuntimeError(f"Audio/video duration gap exceeds three seconds. See {self.run/'sync.json'}")
        return path


def synthetic(d, seconds, delay_ms, width=WIDTH):
    # Exercise timing, mux, audio gap recovery and real-time hardware encoding.
    # Neither the OS audio APIs nor the WGC capture source are used.
    ref=event(d, "video_starting", synthetic=True)
    with (d/"video.log").open("xb") as log:
        sp.run(video_args(None,seconds,120,True,width),cwd=d,stdin=sp.DEVNULL,
               stdout=log, stderr=log,check=True,creationflags=HIDDEN)
    samples=re.findall(rb"\[Eval @ [^]]+\]\s*(\d{16,17}\.\d+)",(d/"video.log").read_bytes())
    zero=round(min(map(float,samples))*1000)+ref["qpc_ns"]-ref["wall_ns"]
    # Known initial audio offset. Pulses at t=.5+delay,1.5+delay,...
    sp.run([AUDIO,"synthetic",str((zero+delay_ms*1_000_000)//100),str(seconds+1)],
           cwd=d,check=True,creationflags=HIDDEN)
    mux(d)
    info=json.loads((d/"sync.json").read_text())
    if info["audio_summary"]["inserted"] != 4800 or info["audio_delay_samples"] != delay_ms*48:
        raise RuntimeError("Incorrect gap reconstruction or timestamp offset")
    decoded=sp.check_output([FF,"-hide_banner","-loglevel","error","-nostdin","-i","capture.mkv",
                             "-map","0:a:0","-f","s16le","-"],cwd=d,creationflags=HIDDEN)
    first=next(i for i in range(len(decoded)//4) if decoded[i*4:i*4+4] != bytes(4))
    if abs(first-(24001+delay_ms*48))>1:
        raise RuntimeError("Decoded pulse at unexpected frame "+str(first))
    if len(decoded)!=seconds*SAMPLE_RATE*4:
        raise RuntimeError("Unexpected decoded audio length")
    levels=sp.check_output([FF,"-hide_banner","-v","error","-xerror","-nostdin","-i","capture.mkv",
                            "-map","0:v:0","-vf","crop=128:128:0:0,scale=1:1,format=gray",
                            "-f","rawvideo","-"],cwd=d,creationflags=HIDDEN)
    flashes=[i for i,y in enumerate(levels) if y>245]
    if len(levels)!=seconds*60 or flashes!=list(range(30,60*seconds,60)):
        raise RuntimeError("Unexpected video sample times "+str(flashes))
    event(d,"synthetic_pass",first_nonzero_sample=first,frames=len(levels),white_frames=flashes)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["start","record","stop","mux","synthetic","check"])
    p.add_argument("tag",nargs="?")
    p.add_argument("--wait",type=int,default=600,help="seconds to wait for a verified game window")
    p.add_argument("--seconds",type=int,help="recording cap from window start, zero or omitted means unlimited")
    p.add_argument("--capture-fps",type=int,choices=[60,90,120,144],default=120)
    p.add_argument("--width",type=int,choices=[1920,2560],default=WIDTH,help="16:9 game capture width")
    p.add_argument("--test-delay-ms",type=int,default=-125,help="synthetic mode only, range -400..400")
    p.add_argument("--managed",action="store_true",help=argparse.SUPPRESS)
    args=p.parse_args()
    if args.managed:
        # Session assigns the job first. An interrupted startup leaves no helpers.
        if args.mode!="record" or sys.stdin.buffer.readline(8)!=b"go\n":
            raise RuntimeError("Missing recording job handshake")
    if args.mode=="check":
        build()
        result=sp.run([AUDIO,"check"],text=True,capture_output=True,creationflags=HIDDEN)
        rg.console(result.stdout or result.stderr,flush=True)
        result.check_returncode()
        return
    if not args.tag or not re.fullmatch("[A-Za-z0-9_-]{1,48}",args.tag):
        p.error("Use a short unique tag")
    d=RUNS/args.tag
    if args.mode=="stop":
        (d/"stop").touch()
        return
    if args.mode=="mux":
        if not (d/"stop").exists():
            p.error("Stop the session before remuxing")
        mux(d)
        return
    test=args.mode=="synthetic"
    if args.seconds is None:
        args.seconds=3 if test else 0
    if args.seconds<0 or (test and not 1<=args.seconds<=30) or not 1<=args.wait:
        p.error("Duration or wait out of range")
    if not -400<=args.test_delay_ms<=400:
        p.error("Test delay out of range")
    build()
    if args.mode=="start":
        launch(d,args)
        return
    d.mkdir(parents=True,exist_ok=False)
    try:
        if test:
            synthetic(d,args.seconds,args.test_delay_ms,args.width)
        else:
            record(d,args)
    except Exception as exc:
        event(d,"error",reason=str(exc))
        raise


if __name__=="__main__":
    main()
