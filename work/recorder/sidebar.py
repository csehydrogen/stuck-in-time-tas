"""Render TAS telemetry beside 1920x1080 or legacy 2560x1440 game recordings.

Usage: python -B recorder/sidebar.py RUN
       python -B recorder/sidebar.py RUN --preview 12.5
Reads RUN/capture.mkv, sync.json and tas.jsonl. No live input capture.
Only a confirmed finish freezes the clock as a third ending. A test_end or
interrupted event freezes the clock under its own label. Markers follow the
logged mouse position only while in use. Keyboard highlights show held keys.
"""
from __future__ import annotations
import argparse
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import subprocess as sp
import time
import textwrap

from PIL import Image, ImageDraw, ImageFont
if __package__:
    from . import recordguard as rg
else:
    import recordguard as rg

ROOT=Path(__file__).resolve().parent
RUNS=ROOT/"runs"
FF=next((ROOT.parent/"recordlab_deps"/"imageio_ffmpeg"/"binaries").glob("ffmpeg-*.exe"))
FONT=Path(os.environ["WINDIR"])/"Fonts"
W,H=512,1440
L,R=34,478
FPS=60
NS=1_000_000_000
PARKED=(1279,719)
LEGACY_PARKED=(710,16)
TERMINAL={"finish","test_end","error","interrupted"}
TIMING_MARKS=TERMINAL|{"start","pending_end","epilogue"}
BG="#0F1521"
CARD="#182231"
LIGHT="#F0F5FB"
SUB="#B8C7DA"
DIM="#8EA4BE"
LINE="#2B394D"
MINT="#66E8C1"
GOLD="#FFC872"
BLUE="#83BDFE"
VIOLET="#BFA1FE"
RED="#FF8B90"
BLACK="#0D2027"
SANS="segoeui"
BOLD="segoeuib"
MED="seguisb"
MONO="consolab"
TOP,BOTTOM=126,208


@lru_cache(maxsize=128)
def font(size,face=SANS):
    return ImageFont.truetype(str(FONT/(face+".ttf")),size)


def label(d,x,y,s,size=22,color=LIGHT,face=MED,anc="lm",limit=0):
    s=str(s)
    f=font(size,face)
    if limit:
        while size>16 and f.getlength(s)>limit:
            size-=1
            f=font(size,face)
        if f.getlength(s)>limit:
            while s and f.getlength(s+"...")>limit:
                s=s[:-1]
            s+="..."
    d.text((x,y),s,font=f,fill=color,anchor=anc)


def spaced(d,x,y,s,color=DIM,size=17,gap=2):
    f=font(size,BOLD)
    for char in s:
        d.text((x,y),char,font=f,fill=color,anchor="lm")
        x+=f.getlength(char)+gap
    return x


def rect(d,box,color,r=8,edge=None):
    d.rounded_rectangle(box,radius=r,fill=color,outline=edge,width=1)


def section(d,y,s):
    x=spaced(d,L,y,s)
    d.line((round(x)+18,y,R,y),fill=LINE,width=1)


def emblem(d,x,y):
    # Pixel hourglass, adapted to the grid used by the small category icons.
    for j,row in enumerate(["111111111","011111110","010000010","011111110","001111100",
                            "000111000","000010000","000101000","001010100","010111010",
                            "011111110","111111111"]):
        for i,n in enumerate(row):
            if n=="1":
                d.rectangle((x+3*i,y+j*3,x+3*i+2,y+j*3+2),fill=MINT)


def pixel(d,x,y,rows,color):
    for j,row in enumerate(rows):
        for i,n in enumerate(row):
            if n=="1":
                d.rectangle((x+i*3,y+j*3,x+i*3+2,y+j*3+2),fill=color)


AFF=[
    ("rodent","Rodent",GOLD,["011000110","111101111","111111111","011111110","010111010","011111110","001101100","000111000"]),
    ("critter","Critter",MINT,["100000001","110101011","111010111","111111111","011111110","111010111","110010011","010010010"]),
    ("beast","Beast",RED,["001101100","101101101","100000001","110010011","001111100","011111110","111111111","011101110"]),
    ("villager","Villager",VIOLET,["001111100","011111110","111111111","111010111","111010111","011111110","001000100","011111110"]),
]
SKILLS=[("rat_f","Rat fight"),("necro_s","Necromancer talk"),("mana_kill","Way of the guard")]
# Stable route IDs from rapid_sim.ORDER. Keep the renderer independent of
# planning code and use the logged phase verbatim for non-numeric labels.
PHASE_NAMES=(
    "Rodents","Fisherman","Scarecrow","Critters","West forest","Guards",
    "Potions","East forest","Sewer entrance","Blacksmith","Caporal",
    "Way of the guard","Priest","Sewer return","Villagers","Samurai",
    "Defense training","Swamp","Necromancer","Chancellor’s ghost",
    "Castle approach","Castle training","Assassin","Chancellor","Altar","Final route")
KEYS=[("W",108,438,66),("E",182,438,66),("R",256,438,66),("T",330,438,66),
      ("BACK",404,438,74),("A",34,505,66),("S",108,505,66),("D",182,505,66),
      ("F",256,505,66),("O",330,505,148),("SHIFT",34,572,192),("SPACE",234,572,244)]
SHORT={"BACK":"BS","SPACE":"GO","SHIFT":"x10","MOUSE":"LMB"}
ALIASES={"BS":"BACK","BACKSPACE":"BACK","GO":"SPACE","LMB":"MOUSE","LSHIFT":"SHIFT","RSHIFT":"SHIFT"}


def number(n):
    if n is None or n=="":return "--"
    if isinstance(n,int):return f"{n:,}"
    if isinstance(n,float):return f"{n:,.2f}".rstrip("0").rstrip(".")
    return str(n)


def backdrop():
    image=Image.new("RGB",(W,H),BG)
    d=ImageDraw.Draw(image)
    d.rectangle((0,0,2,H),fill=LINE)
    d.rectangle((0,0,2,226),fill=MINT)
    d.rectangle((3,0,W,226),fill="#111E29")
    for i in range(7):
        x=320+26*i
        d.polygon([(x,0),(x+11,0),(x-75,94),(x-86,94)],fill="#162532")
    emblem(d,L,29)
    label(d,L+42,46,"Stuck in Time",33,LIGHT,BOLD)
    rect(d,(402,27,R,64),"#203C40",6)
    spaced(d,419,45,"TAS",MINT,19,2)
    spaced(d,L,99,"THIRD ENDING",SUB,18)
    d.line((L,225,R,225),fill="#304451")
    section(d,405,"INPUTS")
    # A small keyboard symbol occupies the gap to the left of W.
    d.rounded_rectangle((44,457,89,483),4,outline=DIM,width=2)
    for j in range(2):
        for i in range(5):
            d.rectangle((50+i*7,462+j*6,53+i*7,464+j*6),fill=DIM)
    d.line((56,477,77,477),DIM,width=2)
    section(d,804,"AFFINITY")
    for i,(_,title,color,rows) in enumerate(AFF):
        y=854+i*45
        pixel(d,L+1,y-11,rows,color)
        label(d,L+45,y,title,23,SUB,MED)
    section(d,1040,"CHARACTER")
    for i,(s,c) in enumerate([("Body",GOLD),("Spirit",BLUE),("Heart",RED),("HP",MINT)]):
        x=34+i*114
        rect(d,(x,1071,x+102,1161),CARD,8)
        label(d,x+51,1094,s,19,c,MED,"mm")
    section(d,1204,"SKILLS")
    for i,(_,s) in enumerate(SKILLS):
        y=1251+i*44
        d.polygon([(L+8,y-6),(L+14,y),(L+8,y+6),(L+2,y)],fill=MINT)
        label(d,L+30,y,s,22,SUB,MED)
    d.line((L,1375,R,1375),fill=LINE)
    label(d,L,1405,"Last verified values",18,DIM,MED)
    return image


@lru_cache(maxsize=64)
def digit(char,width):
    size={39:68,33:58,28:48,29:50}[width]
    f=font(size,MONO)
    mask=Image.new("L",(width,BOTTOM-TOP))
    d=ImageDraw.Draw(mask)
    d.text((mask.width//2,61),char,fill=255,font=f,anchor="ms")
    return mask


def timer_text(ms):
    minutes,rest=divmod(max(0,ms),60000)
    hours,minutes=divmod(minutes,60)
    sec,millis=divmod(rest,1000)
    return f"{hours:02d}:{minutes:02d}:{sec:02d}.{millis:03d}"


def mmss(seconds):
    m,s=divmod(max(0,int(seconds)),60)
    return f"{m}:{s:02d}"


def format_state(text):
    return " ".join(str(text).strip().split())


def cursor_xy(event):
    """Convert a logged logical cursor position to a visible point or None."""
    if event.get("park"):return None
    x,y=round(event["x"]),round(event["y"])
    if (x,y)==PARKED or not (0<=x<1280 and 0<=y<720):
        return None
    if (x,y)==LEGACY_PARKED and event["event"]=="move":
        return None
    return x,y


class Panel:
    def __init__(self,zero):
        self.zero=zero
        self.start=None
        self.finish=None
        self.end_type=None
        self.route_loop=None
        self.phase="New game"
        self.action="Waiting for the run to start"
        self.status=None
        self.status_until=0
        self.play_started=None
        self.plan_seconds=0
        self.checkpoints=[]
        self.stage=""
        self.detail=None
        self.error=False
        self.group_count=0
        self.group_done=0
        self.result_secs=0
        self.stats={}
        self.stat_time=None
        self.xy=(None,None)
        self.held=set()
        self.history=[]
        self.base=backdrop()
        self.clock=self.base.crop((0,TOP,W,BOTTOM))
        paused=self.clock.copy()
        label(ImageDraw.Draw(paused),L,40,"Timer paused",34,DIM,MED)
        self.paused_bytes=paused.tobytes()
        self.header=self.tail=self.last_text=self.clock_bytes=None
        self.dirty=True

    def hit(self,k,down,t):
        if down:
            if k not in self.held:
                self.history.insert(0,k)
                self.history=self.history[:7]
            self.held.add(k)
        else:
            self.held.discard(k)

    def event(self,e):
        k=e["event"]
        t=e["qpc_ns"]-self.zero
        self.dirty=True
        if k=="start" and self.start is None and self.finish is None:
            self.start=t
            self.status=None
            if self.action=="Waiting for the run to start":
                self.action="Run started"
        elif k in TERMINAL and self.finish is None:
            self.finish=t
            self.end_type=k
            self.status=None
            self.error=k in ("error","interrupted")
            self.stage="stopped" if self.error else "finished"
            default={"finish":"Third ending reached","test_end":"Recording test complete"}.get(k,"Run interrupted")
            self.action=format_state(e.get("detail") or e.get("status") or default)
        elif k=="epilogue" and self.end_type=="finish":
            self.action=format_state(e.get("status") or e.get("action") or self.action)
        elif self.finish is not None and k not in {"key","mouse","move","stats"}:
            # A retrospectively confirmed finish can precede other log entries.
            return
        elif k=="phase":
            self.phase=format_state(e.get("phase",self.phase))
            self.action=format_state(e.get("action",self.action))
            self.route_loop=e.get("loop")
            self.status=None
            self.stage=""
            self.play_started=None
            self.checkpoints=[]
            self.plan_seconds=0
        elif k=="decision":
            self.route_loop=e.get("loop",self.route_loop)
            self.plan_seconds=max(0,float(e.get("seconds") or 0))
            self.checkpoints=sorted(((float(mark["at"]),format_state(mark["name"]))
                for mark in e.get("checkpoints",[]) if "name" in mark and "at" in mark),key=lambda point:point[0])
            self.stage="plan"
        elif k in ("input","preview"):
            self.stage=k
            self.group_done=0
            self.group_count=int(e.get("groups",0))
        elif k=="result":
            self.route_loop=e.get("loop",self.route_loop)
            self.result_secs=float(e.get("seconds",0))
            self.stage="result"
        elif k in ("stats","clean_tutorial"):
            self.stats.update({key:v for key,v in e.items() if key not in ("qpc_ns","event")})
            self.stat_time=t
        elif k=="key":
            key=str(e["key"]).upper()
            key=ALIASES.get(key,key)
            fresh=key not in self.held
            self.hit(key,bool(e["down"]),t)
            if self.stage in ("input","preview") and fresh and e["down"] and key in {"W","A","S","D","E","T","R","BACK"}:
                self.group_done=min(self.group_count,self.group_done+1)
            if self.stage=="preview" and self.group_done>=self.group_count and not e["down"]:
                self.stage="play" if self.play_started is not None else "plan"
        elif k in ("mouse","move"):
            self.xy=cursor_xy(e) or (None,None)
            if k=="mouse":
                self.hit("MOUSE",bool(e["down"]),t)
        elif k=="play":
            self.stage="play"
            self.play_started=t
            self.status=None
            self.route_loop=e.get("loop",self.route_loop)
        elif k=="status":
            self.status=format_state(e.get("status",""))
            self.status_until=t+4_000_000_000 if self.start is not None else math.inf

    def activity(self,t):
        if self.stage=="preview":
            return ("Preparing next route",f"{self.group_done:,} / {self.group_count:,}")
        if self.stage=="input":
            return ("Entering route" if self.group_done<self.group_count else "Checking route",
                    f"{self.group_done:,} / {self.group_count:,}")
        if self.stage=="plan" and self.plan_seconds:
            return ("Estimated loop",mmss(self.plan_seconds))
        if self.stage=="result":
            return ("Loop complete",mmss(self.result_secs))
        if self.end_type=="finish" and self.start is not None:
            return ("Third ending","Complete")
        if self.stage!="play":return None
        elapsed=max(0,(t-self.play_started)/1e9)
        # Checkpoints are model predictions, never substitute them for verified stats.
        for at,name in self.checkpoints:
            if at>elapsed:
                return ("Next target  "+name,"est. "+mmss(at-elapsed+.999))
        if self.checkpoints:
            return ("Awaiting confirmation",mmss(elapsed))
        if self.plan_seconds:
            return ("Loop time",mmss(elapsed)+" / ~"+mmss(self.plan_seconds))
        return ("Loop time",mmss(elapsed))

    def redraw(self):
        s=self.stats
        focus=self.held
        image=self.base.copy()
        d=ImageDraw.Draw(image)
        status="READY" if self.start is None else "RTA"
        if self.finish is not None:
            status={"finish":"FINISH","test_end":"TEST END"}.get(self.end_type,"STOPPED")
        color=RED if self.error else GOLD if self.finish is not None else MINT
        if self.start is None:color=DIM
        fsize=18
        tw=min(187,font(fsize,BOLD).getlength(status))
        d.ellipse((R-tw-22,95,R-tw-13,104),fill=color)
        label(d,R,99,status,fsize,color,BOLD,"rm",187)
        spaced(d,L,264,"PHASE")
        loop=self.route_loop if self.route_loop is not None else s.get("loop")
        label(d,R,264,"LOOP  "+number(loop),20,MINT,MONO,"rm",250)
        title=self.phase
        if re.fullmatch(r"[0-9]{1,2}",title) and 1<=int(title)<=len(PHASE_NAMES):
            title=f"{int(title):02d}   {PHASE_NAMES[int(title)-1]}"
        label(d,L,305,title,31,LIGHT,BOLD,"lm",R-L)
        if self.detail:
            label(d,L,339,self.status or self.action,21,GOLD if self.status else SUB,SANS,"lm",R-L)
            title,info=self.detail
            label(d,L,371,title,19,MINT,MED,"lm",R-L-font(19,MONO).getlength(info)-18)
            label(d,R,372,info,19,SUB,MONO,"rm",195)
        else:
            action=textwrap.wrap(self.status or self.action,width=42,break_long_words=False)
            for i,line in enumerate(action[:2]):
                if i==1 and len(action)>2:line+="..."
                label(d,L,346+i*25,line,21,GOLD if self.status else SUB,SANS,"lm",R-L)
        for key,x,y,w in KEYS:
            active=key in focus
            base=MINT if active else "#202E41"
            fg=BLACK if active else LIGHT
            rect(d,(x,y+3,x+w,y+59),"#39A58D" if active else "#34475F",8)
            rect(d,(x,y,x+w,y+55),base,8,None if active else "#314359")
            if key in ("SHIFT","SPACE"):
                word="SHIFT" if key=="SHIFT" else "SPACE"
                label(d,x+19,y+27,word,19,fg,BOLD)
                label(d,x+w-19,y+27,"x10" if key=="SHIFT" else "GO",22,BLACK if active else MINT,MONO,"rm")
            else:
                label(d,x+w//2,y+26,SHORT.get(key,key),24,fg,BOLD,"mm")
        # Mouse coordinates reflect the 1280x720 logical game area.
        m="MOUSE" in focus
        col=MINT if m else SUB
        d.rounded_rectangle((L+3,653,L+29,692),11,outline=col,width=2)
        d.line((L+16,653,L+16,671),col,width=2)
        d.line((L+3,671,L+29,671),col,width=2)
        if m:d.pieslice((L+4,654,L+30,682),180,270,fill=MINT)
        label(d,L+44,671,"LMB",20,col,BOLD)
        for idx,(coord,x) in enumerate((("X",199),("Y",352))):
            label(d,x,673,coord,18,DIM,MONO)
            label(d,x+93,673,str(self.xy[idx]) if self.xy[idx] is not None else "--",23,LIGHT,MONO,"rm")
        label(d,L,738,"Recent",19,DIM,MED)
        x=122
        for i,key in enumerate(self.history):
            word=SHORT.get(key,key)
            width=max(39,round(font(18,MONO).getlength(word))+22)
            if x+width>R:break
            rect(d,(x,719,x+width,757),"#21433F" if i==0 else CARD,6)
            label(d,x+width//2,739,word,18,MINT if i==0 else SUB if i<4 else DIM,MONO,"mm")
            x+=width+7
        if not self.history:
            label(d,122,738,"--",19,SUB,MONO)
        for i,(k,*_) in enumerate(AFF):
            label(d,R,854+i*45,number(s.get(k)),26,LIGHT,MONO,"rm",210)
        for i,k in enumerate(("body","spirit","heart","hp")):
            label(d,85+i*114,1132,number(s.get(k)),27,LIGHT,MONO,"mm",93)
        for i,(k,_) in enumerate(SKILLS):
            label(d,R,1251+i*44,number(s.get(k)),24,LIGHT,MONO,"rm",155)
        if self.stat_time is None or self.start is None:
            valid="--:--:--"
        else:
            valid=timer_text(max(0,self.stat_time-self.start)//1_000_000).split(".")[0]
        label(d,R,1407,valid,19,SUB,MONO,"rm")
        self.header=image.crop((0,0,W,TOP)).tobytes()
        self.tail=image.crop((0,BOTTOM,W,H)).tobytes()
        self.dirty=False

    def chunks(self,t):
        if self.status and t>=self.status_until:
            self.status=None
            self.dirty=True
        detail=self.activity(t)
        if detail!=self.detail:
            self.detail=detail
            self.dirty=True
        if self.dirty:self.redraw()
        if self.start is None:
            return self.header,self.paused_bytes,self.tail
        elapsed=(self.finish if self.finish is not None else t)-self.start
        text=timer_text((elapsed+500000)//1000000)
        color=RED if self.error else GOLD if self.finish is not None else MINT if self.start is not None else SUB
        if (text,color)!=self.last_text:
            if self.last_text and len(self.last_text[0])!=len(text):
                self.last_text=None
                self.clock=self.base.crop((0,TOP,W,BOTTOM))
            split=text.index(".")
            width=39 if split==8 else 33 if split==9 else 29
            start_x=(W-(split*width+112))//2
            for i,ch in enumerate(text):
                if self.last_text and color==self.last_text[1] and ch==self.last_text[0][i]:continue
                mask=digit(ch,width if i<split else 28)
                x=start_x+min(i,split)*width+max(0,i-split)*28
                self.clock.paste("#111E29",(x,0,x+mask.width,mask.height))
                self.clock.paste(color,(x,0,x+mask.width,mask.height),mask)
            self.last_text=(text,color)
            self.clock_bytes=self.clock.tobytes()
        return self.header,self.clock_bytes,self.tail


def _log(d):
    with (d/"tas.jsonl").open(encoding="utf-8-sig") as f:
        for number,line in enumerate(f,1):
            if not line.strip():continue
            e=json.loads(line)
            e["qpc_ns"]=int(e["qpc_ns"])
            yield number,e


def iter_events(d):
    """Stream the log with confirmed end markers restored to their actual time.

    The runner may confirm the earlier fade only after the ending panel appears.
    Keep just the timing records in memory, even for multi-hour TAS sessions.
    A pending_end alone is not evidence of a completed run.
    """
    deferred=sorted((e["qpc_ns"],line,e) for line,e in _log(d) if e["event"] in TIMING_MARKS)
    j=0
    previous=None
    for line,e in _log(d):
        if e["event"] in TIMING_MARKS:continue
        ts=e["qpc_ns"]
        if previous is not None and ts<previous:
            raise ValueError(f"Out-of-order TAS event at line {line}")
        previous=ts
        while j<len(deferred) and deferred[j][:2]<(ts,line):
            yield deferred[j][2]
            j+=1
        yield e
    for _,_,e in deferred[j:]:
        yield e


def read(d):
    sync=json.loads((d/"sync.json").read_text(encoding="utf-8-sig"))
    zero=int(sync["video_zero_qpc_ns"])
    n=int(sync.get("video_frames",0))
    if n<=0:
        progress=rg.tail(d/"mux.progress") or rg.tail(d/"video.progress")
        n=int(re.findall(r"(?m)^frame=(\d+)",progress)[-1])
    return zero,n,iter_events(d)


def dimensions(d):
    sync=json.loads((d/"sync.json").read_text(encoding="utf-8-sig"))
    width=sync.get("video_width")
    if width is None and (d/"video.log").exists():
        with (d/"video.log").open("rb") as f:
            match=re.search(rb"\b(1920|2560)x(1080|1440)\b",f.read(65536))
        if match:width=int(match.group(1))
    if width is None:
        # Old runs without logs still carry resolution in their Matroska stream.
        result=sp.run([FF,"-hide_banner","-nostdin","-i","capture.mkv","-t","0","-f","null","-"],
                      cwd=d,capture_output=True,creationflags=sp.CREATE_NO_WINDOW,timeout=20)
        match=re.search(rb"\b(1920|2560)x(1080|1440)\b",result.stderr)
        if match:width=int(match.group(1))
    if width==1920:return 384,1080
    if width==2560:return 512,1440
    raise ValueError("Unknown capture dimensions")


def frames(zero,events,indices):
    panel=Panel(zero)
    events=iter(events)
    event=next(events,None)
    for k in indices:
        t=(k*NS+FPS//2)//FPS
        while event and event["qpc_ns"]<=t+zero:
            panel.event(event)
            event=next(events,None)
        yield panel.chunks(t)


def pointer_shape(scale,clicked):
    """Small anti-aliased reticle. Open arcs keep the underlying cursor visible."""
    radius=(17 if clicked else 12)*scale
    width=(3.5 if clicked else 2.5)*scale
    def point(r,a):
        return f"{round(8*(radius+r*math.cos(a)))} {round(8*(radius+r*math.sin(a)))}"
    def polygon(points):
        return "m "+points[0]+" l "+" ".join(points[1:])+" "
    parts=[]
    for j in range(4):
        angles=[math.pi*(j/2+.035+.43*k/16) for k in range(17)]
        parts.append(polygon([point(radius,t) for t in angles]+[point(radius-width,t) for t in reversed(angles)]))
    parts.append(polygon([point((4 if clicked else 2.8)*scale,k*math.pi/16) for k in range(32)]))
    return "".join(parts)


def ass_time(cs):
    h,cs=divmod(cs,360000)
    m,cs=divmod(cs,6000)
    s,cs=divmod(cs,100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def markers(d,zero,n,side_w):
    """Time visible intervals to the same first video frame as the sidebar."""
    width=side_w*5
    height=width*9//16
    total=(n*100+FPS-1)//FPS
    changes=[]
    down=False
    for e in iter_events(d):
        if e["event"] not in ("move","mouse"):continue
        t=e["qpc_ns"]-zero
        # ASS stores centiseconds. Floor the time of the *first frame at or
        # after the event*, so a movement can never appear a frame early.
        frame=max(0,(t*FPS+NS-1-FPS//2)//NS)
        if frame>=n:break
        when=frame*100//FPS
        logical=cursor_xy(e)
        xy=None if logical is None else (round(logical[0]*width/1280),
                                         round(logical[1]*height/720))
        if e["event"]=="mouse":down=bool(e["down"])
        state=(xy,down and xy is not None)
        if changes and when==changes[-1][0]:changes.pop()
        if (changes and changes[-1][1:]!=state) or (not changes and xy is not None):
            changes.append((when,*state))
    if not changes:
        return ""
    lines=[
        "[Script Info]","ScriptType: v4.00+",f"PlayResX: {width}",f"PlayResY: {height}",
        "ScaledBorderAndShadow: yes","YCbCr Matrix: TV.601",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Dot,Segoe UI,16,&H00C1E866,&H00C1E866,&H20080D16,&H00000000,0,0,0,0,100,100,0,0,1,1.3,0,5,0,0,0,1",
        "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    scale=side_w/512
    paths=[pointer_shape(scale,b) for b in (False,True)]
    for i,(start,xy,clicked) in enumerate(changes):
        if xy is None:continue
        x,y=xy
        end=changes[i+1][0] if i+1<len(changes) else total
        color="72C8FF" if clicked else "C1E866"
        style="{\\an5\\pos("+str(x)+","+str(y)+")\\p4\\1c&H"+color+"&}"
        lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Dot,,0,0,0,,{style}{paths[int(clicked)]}")
    (d/"pointer.ass").write_text("\n".join(lines)+"\n",encoding="utf8")
    return ",ass=filename=pointer.ass"


def render(d,zero,n,events,pointer=True,*,source=frames,basename="broadcast",start_frame=0):
    target=d/(basename+".mp4")
    if target.exists():raise FileExistsError(target)
    rg.ensure_space(d,rg.RESERVE+rg.export_bytes(n/FPS))
    # The only overlay on the playfield is the optional input marker.
    # Its existing process audio is the sole audio input, already aligned by capture.py.
    # Exact 1/60 time base avoids selecting the preceding sidebar frame when
    # Matroska rounds game PTS to milliseconds. hstack leaves the playfield intact.
    side_w,side_h=dimensions(d)
    cursor=markers(d,zero,n,side_w) if pointer else ""
    if not 0<=start_frame<n or start_frame%FPS:raise ValueError("Expected an in-range whole second")
    # The intermission switches color tags. Reinitializing filters would reset
    # setpts=N and stop hstack at the boundary. Dimensions stay fixed.
    seek=["-ss",str(start_frame//FPS)] if start_frame else []
    video_clock=f"N+{start_frame}{cursor},setpts=N" if start_frame else "N"+cursor
    filt=(f"[0:v]settb=1/60,setpts={video_clock}[bg];"
          f"[1:v]scale={side_w}:{side_h}:flags=bicubic:out_color_matrix=bt601:out_range=tv,format=yuv420p[side];"
          "[bg][side]hstack=shortest=1,setparams=range=tv:colorspace=smpte170m:color_primaries=bt709:color_trc=bt709[v]")
    # For large MP4s, reserve space in the output file's front for the index.
    # Avoid copying the entire recording a second time as faststart would.
    index=["-movflags","+faststart"] if n<60*3600 else ["-moov_size",str(min(2_000_000_000,4_000_000+n*52))]
    cmd=[FF,"-hide_banner","-nostdin","-y","-nostats","-stats_period","3","-progress",basename+".progress",
           *seek,"-reinit_filter","0","-i","capture.mkv","-f","rawvideo","-pixel_format","rgb24","-video_size","512x1440",
           "-framerate","60","-i","pipe:0","-filter_complex",filt,"-map","[v]",*(["-an"] if start_frame else ["-map","0:a:0"]),
         "-c:v","h264_nvenc","-preset","p3","-profile:v","high","-rc","vbr","-cq","17",
         "-b:v","4500k","-maxrate",str(rg.MP4_MAX),"-bufsize",str(4*rg.MP4_MAX),"-g","120","-r","60","-fps_mode","cfr",
         "-colorspace","smpte170m","-color_primaries","bt709","-color_trc","bt709","-color_range","tv",
         "-c:a","aac","-b:a",str(rg.AAC),"-video_track_timescale","600",*index,basename+".partial.mp4"]
    started=time.monotonic()
    with (d/(basename+".log")).open("wb") as log:
        child=sp.Popen(cmd,cwd=d,stdin=sp.PIPE,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW)
        with rg.guard(child,d,basename+".progress",basename+".partial.mp4"):
            with child.stdin as pipe:
                for i,chunks in enumerate(source(zero,events,range(start_frame,n))):
                    pipe.writelines(chunks)
                    if (i+1)%36000==0:
                        rg.console(f"{i+1:,}/{n-start_frame:,} frames   {(i+1)/(time.monotonic()-started):.1f} fps",flush=True)
            if child.wait():raise RuntimeError("FFmpeg failed, see "+str(d/(basename+".log")))
    count=int(re.findall(r"(?m)^frame=(\d+)",rg.tail(d/(basename+".progress")))[-1])
    if count!=n-start_frame:
        raise RuntimeError(f"Encoded {count} frames but expected {n-start_frame}. Partial file preserved.")
    (d/(basename+".partial.mp4")).rename(target)
    rg.console(f"{target}   {count} frames   {count/(time.monotonic()-started):.1f} fps")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run")
    p.add_argument("--preview",type=float,metavar="SECONDS",help="render the sidebar alone at a video timestamp")
    p.add_argument("--no-marker",action="store_true",help="hide the TAS position marker over the game")
    a=p.parse_args()
    if not re.fullmatch("[A-Za-z0-9_-]{1,48}",a.run):p.error("Invalid run tag")
    d=RUNS/a.run
    zero,n,events=read(d)
    if a.preview is not None:
        k=round(a.preview*FPS)
        if not 0<=k<n:p.error("Preview outside video")
        chunks=next(frames(zero,events,[k]))
        path=d/f"sidebar-{k}.png"
        image=Image.frombytes("RGB",(W,H),b"".join(chunks))
        dims=dimensions(d)
        if dims!=image.size:image=image.resize(dims,Image.Resampling.LANCZOS)
        image.save(path)
        rg.console(path)
    else:
        render(d,zero,n,events,not a.no_marker)


if __name__=="__main__":main()
