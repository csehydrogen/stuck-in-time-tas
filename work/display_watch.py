"""Passive display topology log. No input, power or display settings are changed."""
from pathlib import Path
from datetime import datetime
import ctypes as c
import json,sys,time
from tas_displays import displays
def snapshot():
    try:area=displays()
    except RuntimeError:area=[]
    active=c.c_uint32()
    modes=c.c_uint32()
    result=c.windll.user32.GetDisplayConfigBufferSizes(2,c.byref(active),c.byref(modes))
    return dict(desktops=area,active_paths=active.value if result==0 else None)
def watch(limit):
    path=Path(__file__).resolve().parent/('monitors_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.jsonl')
    print(path,flush=True)
    started=time.monotonic()
    last=None
    nextbeat=0
    with path.open('x',encoding='utf8') as f:
        while True:
            now=time.monotonic()
            data=snapshot()
            if data!=last or now>=nextbeat or now-started>=limit:
                f.write(json.dumps(dict(time=datetime.now().isoformat(timespec='milliseconds'),event='change' if last!=data else 'steady',**data))+'\n')
                f.flush()
                last=data;nextbeat=now+15
            if now-started>=limit:return
            time.sleep(.2)

def check(seconds=50):
    """Interactive read-only check. Report continuity without assuming power state."""
    target=snapshot()['desktops']
    if not target or tuple(target[0][2:])!=(2560,1440):
        print('No 2560x1440 display found. Turn on the target monitor and try again.')
        return
    print('Target display',target[0])
    print('Leave this window open. Turn off only the target monitor for 15 seconds, then turn it back on.')
    print('This check monitors display connections without changing resolution or brightness.',flush=True)
    start=time.monotonic()
    previous=target
    changed=missing=False
    while time.monotonic()-start<seconds:
        data=snapshot()['desktops']
        if previous!=data:
            print(f'{time.monotonic()-start:.1f} s', data or 'No displays detected',flush=True)
            previous=data
            changed=True
        if target[0] not in data:missing=True
        time.sleep(.2)
    if missing:print('The 2560x1440 display disconnected or moved. This can interrupt recording.')
    elif changed:print('The 2560x1440 display stayed in place, but the other displays changed.')
    else:print('Windows reported no display changes. Check the position of the game window separately.')

if __name__=='__main__':
    if '--check' in sys.argv:check()
    else:watch(int(sys.argv[1]) if len(sys.argv)>1 else 90)
