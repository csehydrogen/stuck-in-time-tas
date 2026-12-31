"""Bounded disk use and process monitoring shared by the capture and renderer."""
import contextlib
import json
import shutil
import sys
import threading
import time

GB=1_000_000_000
RESERVE=24*GB
VIDEO_MAX=4_500_000
MP4_MAX=5_600_000
AAC=192_000
PCM=48_000*4*8

def console(*args,**kwargs):
    if sys.stdout is not None:
        try:print(*args,**kwargs)
        except (OSError,ValueError):pass

def size(path):
    try:return path.stat().st_size
    except FileNotFoundError:return 0

def write_json(path, data):
    # A reader may have a Windows handle without FILE_SHARE_DELETE for a moment.
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2),encoding="utf8")
    for retry in range(20):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if retry==19:raise
            time.sleep(.025)

def tail(path,n=2048):
    if not path.is_file():return ""
    with path.open("rb") as f:
        f.seek(max(0,f.seek(0,2)-n))
        return f.read().decode("ascii",errors="replace")

def export_bytes(seconds):
    return int((MP4_MAX+AAC)*seconds/8*1.025)+8_000_000

def plan_bytes(seconds):
    raw=int((VIDEO_MAX+PCM)*seconds/8*1.025)+5_000_000
    return 2*raw+export_bytes(seconds)+RESERVE

def ensure_space(folder,required):
    free=shutil.disk_usage(folder).free
    if free<required:
        raise OSError(f"{free/GB:.1f} GB free, need {required/GB:.1f} GB with disk reserve")

@contextlib.contextmanager
def guard(child,d,progress,output):
    """Detect stalled FFmpeg even when the main thread is blocked writing a pipe."""
    finished=threading.Event()
    failed=[]
    def watch():
        previous=(-1,-1)
        updated=time.monotonic()
        while not finished.wait(3) and child.poll() is None:
            try:
                ensure_space(d,RESERVE//2)
                current=size(d/progress),size(d/output)
                if current!=previous:
                    previous=current
                    updated=time.monotonic()
                elif time.monotonic()-updated>240:
                    raise TimeoutError("No FFmpeg output or progress for four minutes")
            except Exception as exc:
                failed.append(exc)
                child.terminate()
                break
    watcher=threading.Thread(target=watch,name="FFmpeg progress monitor",daemon=True)
    watcher.start()
    try:
        yield
    finally:
        finished.set()
        watcher.join(timeout=5)
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=10)
        if failed:raise failed[0]
