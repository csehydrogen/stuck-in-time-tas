"""Check both capture backends at the title. No save reset or run inputs."""
from recorder.install_paths import STEAM
from tas_standalone import (cap,game,tas_displays,Runner,Events,guard,close_own,EXE,DEFAULT,sp,time,datetime)
from tas_regions import grab_regions,grab_window_regions,REGIONS
from tas_ui import title_type
import numpy as np

def main():
    tas_displays.select_virtual()
    guard()
    name='sit_titleprobe_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    d=cap.RUNS/name
    d.mkdir()
    out=Events(d)
    g=Runner(out,record=False)
    expected='existing' if DEFAULT.exists() else 'new'
    try:
        steam=STEAM
        sp.Popen([str(steam),'-applaunch','1814010'],cwd=steam.parent,creationflags=sp.CREATE_NO_WINDOW)
        g.attach(55)
        g.wait(1.25)
        try:game.menu(g)
        except Exception as exc:
            print('menu failure',str(exc),g.box(),flush=True)
            if g.box()!=tas_displays.target():raise
        g.park()
        g.wait(1.)
        for kind in ['title','state','ending','state','title']:
            box=g.box()
            before,amount=grab_regions(box,kind)
            g.check()
            t=time.perf_counter()
            window,pixels=grab_window_regions(g.h,box,kind)
            dt=time.perf_counter()-t
            g.check()
            if kind=='title':
                from tas_play import mark
                mark(d,'desktop',before[130:633,345:1090])
                mark(d,'window',window[130:633,345:1090])
                print(name,flush=True)
            errors=[float(np.abs(before[y:b,x:r]-window[y:b,x:r]).mean()) for x,y,r,b in REGIONS[kind]]
            print(kind,box,amount,pixels,'ms',round(dt*1000,1),'mean absolute differences',errors,flush=True)
            if kind=='title':print('menu classifications',title_type(before),title_type(window),flush=True)
            assert amount==pixels and max(errors)<8
            if kind=='title':assert title_type(window)==title_type(before)==expected
        print('QHD window source verified',flush=True)
    finally:
        g.release()
        if g.h:close_own(g,d)
        tas_displays.unpark_after_exit(g.park_xy)
        out.close()

if __name__=='__main__':main()
