"""LiveSplit Core layout replay. The official x64 build provides layout states.
Render those states with Pillow, caching split rows and clock glyphs for 60 fps.
"""
import argparse,bisect,re
from functools import lru_cache
from PIL import Image,ImageDraw
if __package__:
    from . import sidebar as sb,ls_splits as ls
else:
    import sidebar as sb,ls_splits as ls
W,H=512,1440
BASE=(15,15,15)
FG=(249,249,249)
SUB=(199,199,199)
ROW=862
FLOOR=1036

def mix(first,second,f):
    return tuple(round(a*(1-f)+b*f) for a,b in zip(first,second))
def rgb(c):
    return mix(BASE,[v*255 for v in c[:3]],c[3])
def fade(image,top,bottom,pair):
    brush=ImageDraw.Draw(image)
    for y in range(top,bottom):
        brush.line((0,y,W,y),mix(pair[0],pair[1],(y-top)/(bottom-top)))
def label(d,x,y,s,size,col=FG,face=sb.MED,anc='lm',limit=0):
    sb.label(d,x,y,s,size,col,face,anc,limit)
def clock(ms,places=3):
    sec,f=divmod(max(0,ms),1000)
    minutes,sec=divmod(sec,60)
    h,m=divmod(minutes,60)
    whole=f'{h}:{m:02d}:{sec:02d}' if h else f'{m}:{sec:02d}'
    return whole+'.'+f'{f:03d}'[:places]
def line(d,y,fill='#606060'):
    d.line((0,y,W,y),fill,width=2)

def top(layout,count):
    image=Image.new('RGB',(W,ROW),rgb(layout['background']['Plain']))
    d=ImageDraw.Draw(image)
    title=layout['components'][0]['Title']
    splits=layout['components'][1]['Splits']
    fade(image,0,105,[rgb(c) for c in title['background']['Vertical']])
    label(d,256,34,title['line1'][-1],39,FG,sb.BOLD,'mm',478)
    label(d,256,81,title['line2'][-1],30,FG,sb.MED,'mm',478)
    line(d,106)
    rows=splits['splits']
    three=count==3
    short=not three and count<=9
    start=157 if short else 108
    if short:
        label(d,16,130,'Split',23,SUB)
        label(d,298,130,'Segment',23,SUB,sb.MED,'rm')
        label(d,496,130,'Time',23,SUB,sb.MED,'rm')
    dy=(ROW-start)/(3 if three else max(7,len(rows)))
    active=[rgb(c) for c in splits['current_split_gradient']['Vertical']]
    backgrounds=[rgb(c) for c in splits['background']['Alternating']]
    for i,row in enumerate(rows):
        y=round(start+dy*i)
        y2=round(start+dy*(i+1))
        center=(y+y2)//2
        current=row['is_current_split']
        if current:fade(image,y,y2,active)
        else:d.rectangle((0,y,W,y2-1),fill=backgrounds[i%2])
        if i and splits['show_thin_separators']:
            d.line((0,y,W,y),'#303030' if not current else '#689bfd')
        if i==len(rows)-1 and splits['show_final_separator']:line(d,y)
        if three:
            values=row['columns']
            light=FG if current else SUB
            label(d,21,y+52,f'{i+1:02}',27,light,sb.MED)
            label(d,81,y+50,row['name'],42,FG,sb.BOLD,'lm',404)
            label(d,21,y+125,'Segment',25,light,sb.MED)
            label(d,490,y+125,'Time',25,light,sb.MED,'rm')
            label(d,21,y+180,values[-1]['value'] or '—',33,FG,sb.MED,'lm',205)
            label(d,490,y+180,values[0]['value'],39,FG,sb.BOLD,'rm',248)
            continue
        label(d,15,center-2,row['name'],30 if short else 28,FG,
              sb.BOLD if current else sb.MED,'lm',166 if short else 289)
        values=row['columns']
        if short:
            label(d,298,center-2,values[-1]['value'],25,FG if current else SUB,sb.MED,'rm',108)
        label(d,496,center-2,values[0]['value'],31 if short else 28,
              rgb(values[0]['visual_color']),sb.BOLD if current else sb.MED,'rm',184)
    line(d,ROW-2)
    return image.tobytes()

@lru_cache(maxsize=20)
def glyph_row(size,height,baseline,colors):
    atlas={}
    sheet=Image.new('RGB',(90,height),BASE)
    fade(sheet,0,height,colors)
    for ch in '0123456789:.':
        f=sb.font(size,sb.BOLD)
        w=round(f.getlength(ch))
        mask=Image.new('L',(w,height))
        ImageDraw.Draw(mask).text((0,baseline),ch,font=f,anchor='ls',fill=255)
        glyph=Image.new('RGB',mask.size,BASE)
        glyph.paste(sheet.crop((0,0,w,height)),(0,0),mask)
        atlas[ch]=glyph
    return atlas

class Clocks:
    def __init__(self):
        self.img=Image.new('RGB',(W,FLOOR-ROW),BASE)
        d=ImageDraw.Draw(self.img)
        line(d,114)
        label(d,15,141,'Current Segment',26,FG)
        line(d,FLOOR-ROW-2)
        self.last={}
    def show(self,name,y,text,main,frac,height,baseline,colors):
        idx=text.index('.')
        left=glyph_row(main,height,baseline,colors)
        right=glyph_row(frac,height,baseline,colors)
        glyphs=[(left if i<idx else right)[ch] for i,ch in enumerate(text)]
        w=sum(g.width for g in glyphs)
        sig=(colors,main,len(text),w)
        old=self.last.get(name)
        changed=old is None or old[0]!=sig
        if changed:self.img.paste(BASE,(0 if y==0 else 242,y,W,y+height))
        x=498-w
        for i,g in enumerate(glyphs):
            if changed or old[1][i]!=text[i]:self.img.paste(g,(x,y))
            x+=g.width
        self.last[name]=(sig,text)
    def update(self,ms,split,colors):
        t=clock(ms)
        size=87 if len(t)<=9 else 75 if len(t)==11 else 67
        self.show(0,0,t,size,round(size*.64),113,87,colors)
        self.show(1,117,clock(split,2),32,28,52,36,(FG,FG))
        return self.img.tobytes()

@lru_cache(maxsize=48)
def lower(loop,action,prev,stats):
    image=Image.new('RGB',(W,186),BASE)
    d=ImageDraw.Draw(image)
    fade(image,0,53,[(33,33,33),BASE])
    label(d,15,24,'Previous Segment',26)
    label(d,496,24,prev,28,FG,sb.MED,'rm')
    label(d,15,79,'Loop '+str(loop or 0),26)
    label(d,496,79,action,27,FG,sb.MED,'rm',293)
    line(d,105,'#393939')
    for x,name,value in zip((88,256,424),('Rodent','Critter','Villager'),stats):
        label(d,x,127,name+' Affinity',20,SUB,sb.MED,'mm',160)
        label(d,x,161,str(value) if value is not None else '-',27,FG,sb.BOLD,'mm')
    line(d,184)
    return image.tobytes()

@lru_cache(maxsize=64)
def keys(held,history):
    im=Image.new('RGB',(W,218),BASE)
    d=ImageDraw.Draw(im)
    label(d,15,23,'Inputs',24)
    label(d,495,23,'  '.join(history),22,SUB,sb.MED,'rm',371)
    for row,names in enumerate([('W','E','R','T','BACK'),('A','S','D','F','O'),('SHIFT','SPACE','LMB')]):
        slots=[1,1,1,1,1] if len(names)==5 else [1.4,2.4,1.2]
        x=14
        for name,width in zip(names,slots):
            y=50+row*54
            end=round(x+98*width)-6
            active=name in held
            d.rounded_rectangle((x,y,end,y+46),radius=4,fill='#e6efff' if active else '#232323',
                outline='#75a6ff' if active else '#484848',width=2)
            label(d,(x+end)//2,y+22,'BS' if name=='BACK' else name,22,
                  '#0b2246' if active else FG,sb.BOLD,'mm')
            x=end+6
    return im.tobytes()

def generate(data,states,zero,events,indices):
    events=iter(events)
    event=next(events,None)
    times=data['times']
    held=set()
    history=[]
    loop=0
    action='Main Menu'
    stats=(None,None,None)
    clocks=Clocks()
    start,end=data['start'],data['end']
    last=None
    for k in indices:
        now=zero+(k*ls.NS+sb.FPS//2)//sb.FPS
        # Only align the synthetic gap captions to the nearest frame.
        # Real input and timing events stay on the original performance clock.
        while event and event['qpc_ns']<=now+(ls.NS//(2*sb.FPS) if event['event'] in ('gap_start','gap_end') else 0):
            e=event
            what=e['event']
            if what in ('gap_start','gap_end','resume'):
                action={'gap_start':'Recording Gap','gap_end':'Main Menu','resume':'Continue'}[what]
                if what=='gap_start':
                    held.clear()
                    history=[]
            if what=='phase':
                action='Tutorial' if e['phase']=='Tutorial' else 'Planning' if 'loop' in e else action
                loop=e.get('loop',loop)
            if what=='stats':stats=tuple(e.get(n) for n in ('rodent','critter','villager'))
            if what in ('input','preview','play','result','clean_tutorial','decision','preview_check'):
                action=dict(input='Entering Route',preview='Next Route',play='Running',result='Checking',clean_tutorial='Planning',decision='Planning',preview_check='Checking')[what]
            if what in ('key','mouse'):
                key='LMB' if what=='mouse' else e['key']
                if e['down']:
                    held.add(key)
                    history=([{'BACK':'BS'}.get(key,key)]+history)[:7]
                else:held.discard(key)
            event=next(events,None)
        started=start is not None and now>=start
        ended=end is not None and now>=end
        idx=bisect.bisect_right(times,now) if started else 0
        state=idx+int(started)
        if state!=last:
            layout=states[state]
            header=top(layout,len(data['names']))
            timer=layout['components'][-1]['Timer']
            colors=(rgb(timer['top_color']),rgb(timer['bottom_color']))
            last=state
        prev=clock((times[idx-1]-(times[idx-2] if idx>=2 else start))//1000000,2) if idx else '-'
        if ended:
            action={'finish':'Finished','test_end':'Test Complete'}.get(data['mode'],'Stopped')
            if data['mode'] not in ('finish','test_end'):colors=((255,140,140),(205,66,66))
        ms=((end if ended else now)-start)//1000000 if started else 0
        segment_start=(times[idx-1] if idx else start)
        segment=((end if ended else now)-segment_start)//1000000 if started else 0
        if ended and idx==len(times) and idx and times[-1]==end:
            segment=(end-(times[-2] if idx>1 else start))//1000000
            prev=clock((times[-2]-(times[-3] if idx>2 else start))//1000000,2) if idx>1 else '-'
        yield (header,clocks.update(ms,segment,colors),lower(loop,action,prev,stats),keys(frozenset(held),tuple(history)))

def prepare(d,save=True):
    data=ls.build(d)
    if save:ls.write_files(d,data)
    return data,ls.layouts(data)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run')
    p.add_argument('--preview',type=float)
    p.add_argument('--no-marker',action='store_true')
    a=p.parse_args()
    if not re.fullmatch('[A-Za-z0-9_-]{1,48}',a.run):p.error('Invalid run tag')
    d=sb.RUNS/a.run
    zero,n,events=sb.read(d)
    data,states=prepare(d)
    def feed(z,e,idx):return generate(data,states,z,e,idx)
    if a.preview is not None:
        k=round(a.preview*sb.FPS)
        if not 0<=k<n:p.error('Preview outside video')
        chunks=next(feed(zero,events,[k]))
        Image.frombytes('RGB',(W,H),b''.join(chunks)).save(d/'livesplit-preview.png')
    else:
        sb.render(d,zero,n,events,not a.no_marker,source=feed,basename='livesplit')

if __name__=='__main__':main()
