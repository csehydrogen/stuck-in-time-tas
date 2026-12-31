"""Offline checks. No game, input, recorder, microphone or desktop access.

python -B recorder/sidebar_test.py
python -B recorder/sidebar_test.py --render

The second command also postprocesses a temporary copy of the three-second
synthetic test3 capture, then verifies MP4 frame count, audio and cursor timing.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

if __package__:
    from . import sidebar as s
else:
    import sidebar as s


def write_log(d,zero,events):
    with (d/"tas.jsonl").open("w",encoding="utf8") as f:
        for ms,event,fields in events:
            row=dict(qpc_ns=zero+ms*1_000_000,event=event,**fields)
            f.write(json.dumps(row)+"\n")


def mouse(ms=0):
    return [(ms,"move",dict(x=1279,y=719)),
            (ms+51,"move",dict(x=640,y=360)),
            (ms+102,"mouse",dict(x=640,y=360,down=True)),
            (ms+180,"mouse",dict(x=640,y=360,down=False)),
            (ms+223,"move",dict(x=1279,y=719))]


def timeline(d,zero):
    write_log(d,zero,mouse()+[
        (240,"phase",dict(phase="Test",action="Entering route",loop=730)),
        (300,"start",{}),
        (340,"stats",dict(loop=729,body=219,spirit=320,heart=114,hp=25.3,
                          necro_s=78,rat_f=132,mana_kill=4,rodent=52,critter=21,villager=12,beast=0)),
        (400,"input",dict(groups=4)),
        (420,"key",dict(key="T",down=True)),
        (441,"key",dict(key="T",down=False)),
        (500,"play",{}),
        (1400,"pending_end",{}),
        (1800,"status",dict(status="Pending confirmation")),
        (1400,"finish",dict(verified_ns=zero+2*s.NS)),
        (2450,"epilogue",dict(status="Third ending confirmed"))])
    panel=s.Panel(zero)
    assert panel.chunks(0)[1]==panel.paused_bytes
    events=list(s.iter_events(d))
    assert events==sorted(events,key=lambda e:e["qpc_ns"])
    for e in events:
        panel.event(e)
        panel.chunks(e["qpc_ns"]-zero)
        if e["event"]=="key":
            assert ("T" in panel.held)==e["down"]
        if e["event"]=="play":
            assert not panel.held and "SPACE" not in panel.history
    panel.chunks(12*3600*s.NS)
    assert panel.last_text[0]=="00:00:01.100" and panel.end_type=="finish"
    assert panel.action=="Third ending confirmed" and panel.route_loop==730
    assert panel.xy==(None,None)
    for kind in ("test_end","interrupted","error","pending_end"):
        panel=s.Panel(zero)
        panel.event(dict(event="start",qpc_ns=zero))
        panel.event(dict(event=kind,qpc_ns=zero+12*3600*s.NS))
        panel.chunks((12*3600+1)*s.NS)
        expected="12:00:01.000" if kind=="pending_end" else "12:00:00.000"
        assert panel.last_text[0]==expected and panel.end_type!="finish"
    return events


def ff(d,*args):
    return subprocess.check_output([s.FF,"-v","error","-nostdin",*args],
                                   cwd=d,creationflags=subprocess.CREATE_NO_WINDOW)


def check_marker(d,zero):
    for h in (0,11,12):
        ms=h*3_600_000
        write_log(d,zero,mouse(ms))
        offset=h*3600*s.FPS
        marker=s.markers(d,zero,offset+60,512)
        assert marker
        # A short synthetic black canvas with a shifted timebase lets libass
        # evaluate hour 12 without producing twelve hours of actual footage.
        filt=f"settb=1/60,setpts=N+{offset}"+marker+",crop=100:100:1230:670,format=gray"
        data=ff(d,"-f","lavfi","-i","color=black:s=2560x1440:r=60","-vf",filt,
                "-frames:v","20","-fps_mode","passthrough","-f","rawvideo","-")
        levels=[sum(data[i:i+10000]) for i in range(0,len(data),10000)]
        assert len(levels)==20
        assert [i for i,x in enumerate(levels) if x]==list(range(4,14))
        assert [i for i,x in enumerate(levels) if x==max(levels)]==list(range(7,11))
    write_log(d,zero,[(0,"move",dict(x=1279,y=719)),
                      (20,"move",dict(x=710,y=16)),
                      (21,"move",dict(x=500,y=200)),(22,"move",dict(x=1279,y=719))])
    assert not s.markers(d,zero,60,512)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--render",action="store_true")
    args=p.parse_args()
    with TemporaryDirectory(prefix="sidebar_check_",dir=s.ROOT) as tmp:
        d=Path(tmp)
        zero=140_000_000_000_000
        if args.render:
            for filename in ("sync.json","capture.mkv"):
                shutil.copy2(s.RUNS/"test3"/filename,d/filename)
            zero,n,_=s.read(d)
            assert n==180
        events=timeline(d,zero)
        if args.render:
            s.render(d,zero,n,iter(events))
            for track in ("capture.mkv","broadcast.mp4"):
                raw=ff(d,"-i",track,"-map","0:a:0","-f","s16le","-")
                assert len(raw)==3*48000*4
                assert max(memoryview(raw).cast("h"))>2000
        check_marker(d,zero)
    print("Passed sidebar timing, input and cursor checks", "and MP4 export" if args.render else "")


if __name__=="__main__":
    main()
