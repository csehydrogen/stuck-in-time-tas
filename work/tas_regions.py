"""Source-limited Win32 reads for TAS recognition, separate from game recording."""
import ctypes as c
from ctypes import wintypes as w
from functools import lru_cache
import struct
import numpy as np

# Coordinates in the detector's 1280 x 720 grid. Rectangles are half-open.
REGIONS = {
    'state': ((749,644,834,679), (859,685,971,707), (945,4,998,48), (1010,37,1115,264)),
    'title': ((345,130,1090,633),),
    'ending': ((248,8,1013,701),),
    'client': ((0,0,1280,720),),  # Legacy screenshot tools only.
}

@lru_cache(maxsize=24)
def layout(width, height, kind):
    """Map to native pixels before issuing any copy. Pack strips vertically."""
    strips = []
    pitch = offset = pixels = 0
    for x,y,r,b in REGIONS[kind]:
        left, top = x*width//1280, y*height//720
        right, bottom = (r*width+1279)//1280, (b*height+719)//720
        cw, ch = right-left, bottom-top
        if width % 1280 == 0 and height % 720 == 0:
            dx, dy = width//1280, height//720
            xs, ys = slice(dx//2,None,dx), slice(dy//2,None,dy)
        else:
            xs = ((2*np.arange(x,r)+1)*width)//2560-left
            ys = (((2*np.arange(y,b)+1)*height)//1440-top)[:,None]
        strips.append((left,top,cw,ch,offset,slice(y,b),slice(x,r),ys,xs))
        pitch = max(pitch,cw)
        offset += ch
        pixels += cw*ch
    return pitch,offset,pixels,strips

@lru_cache(None)
def api():
    u, g = (c.WinDLL(n, use_last_error=True) for n in ('user32','gdi32'))
    handle, num, ptr = w.HANDLE, c.c_int, c.c_void_p
    for fn, result, args in (
        (u.GetDC,handle,[w.HWND]), (u.ReleaseDC,num,[w.HWND,handle]),
        (g.CreateCompatibleDC,handle,[handle]), (g.DeleteDC,w.BOOL,[handle]),
        (g.CreateDIBSection,handle,[handle,ptr,w.UINT,c.POINTER(ptr),handle,w.DWORD]),
        (g.SelectObject,handle,[handle,handle]), (g.DeleteObject,w.BOOL,[handle]),
        (g.BitBlt,w.BOOL,[handle,num,num,num,num,handle,num,num,w.DWORD]),
        (g.GdiFlush,w.BOOL,[])):
        fn.restype, fn.argtypes = result, args
    return u,g

def grab_regions(box, kind):
    left,top,width,height = box
    pitch,rows,pixels,strips = layout(width,height,kind)
    info = c.create_string_buffer(struct.pack('<IiiHHIIiiII',40,pitch,-rows,1,32,0,0,0,0,0,0)+bytes(4))
    bits = c.c_void_p()
    u,g = api()
    src = u.GetDC(None)
    if not src: raise c.WinError(c.get_last_error())
    dst = bitmap = old = None
    try:
        dst = g.CreateCompatibleDC(src)
        if not dst: raise c.WinError(c.get_last_error())
        bitmap = g.CreateDIBSection(src,info,0,c.byref(bits),None,0)
        if not bitmap or not bits.value: raise c.WinError(c.get_last_error())
        old = g.SelectObject(dst,bitmap)
        if not old: raise c.WinError(c.get_last_error())
        for x,y,cw,ch,off,*_ in strips:
            if not g.BitBlt(dst,0,off,cw,ch,src,left+x,top+y,0x00CC0020):
                raise c.WinError(c.get_last_error())
        if not g.GdiFlush(): raise c.WinError(c.get_last_error())
        raw = np.ctypeslib.as_array((c.c_ubyte*(pitch*rows*4)).from_address(bits.value)).reshape(rows,pitch,4)
        return _canvas(raw,strips),pixels
    finally:
        if old: g.SelectObject(dst,old)
        if bitmap: g.DeleteObject(bitmap)
        if dst: g.DeleteDC(dst)
        u.ReleaseDC(None,src)

def _canvas(raw,strips):
    # Sparse compatibility canvas. Unused rows and columns contain no captured pixels.
    im = np.zeros((720,1280,3),dtype=np.int16)
    for x,y,cw,ch,off,oy,ox,ys,xs in strips:
        im[oy,ox] = raw[off:off+ch,:cw][ys,xs,2::-1]
    return im

def _window_pixels(hwnd,width,height,strips,pitch,rows):
    """After a display move, capture source rectangles in game-window coordinates."""
    import subprocess as sp
    from recorder.capture import FF
    if not hwnd:raise ValueError('Missing game window')
    filters=[]
    for i,(x,y,cw,ch,*_) in enumerate(strips):
        filters.append(
            f'gfxcapture=hwnd={int(hwnd)}:capture_cursor=0:capture_border=0:'
            f'crop_left={x}:crop_top={y}:crop_right={width-x-cw}:crop_bottom={height-y-ch}:'
            f'width={cw}:height={ch}:resize_mode=crop:max_framerate=60,'
            f'hwdownload,format=bgra,setpts=PTS-STARTPTS,pad={pitch}:{ch}:0:0[r{i}]')
    if len(strips)>1:
        filters.append(''.join(f'[r{i}]' for i in range(len(strips)))+
                       f'vstack=inputs={len(strips)}[roi]')
    output='[roi]' if len(strips)>1 else '[r0]'
    cmd=[str(FF),'-nostdin','-hide_banner','-loglevel','error',
         '-init_hw_device','d3d11va=dx:0','-filter_hw_device','dx',
         '-filter_complex',';'.join(filters),'-map',output,'-an','-frames:v','1',
         '-pix_fmt','bgra','-threads','1','-f','rawvideo','pipe:1']
    try:
        response=sp.run(cmd,creationflags=sp.CREATE_NO_WINDOW,capture_output=True,timeout=4)
    except sp.TimeoutExpired as e:
        raise OSError('Timed out reading the game window') from e
    if response.returncode:
        raise OSError('Game window capture failed: '+response.stderr[-800:].decode(errors='replace'))
    return response.stdout

def grab_window_regions(hwnd,box,kind):
    if kind=='client':raise ValueError('Window read must be region limited')
    _,_,width,height=box
    pitch,rows,pixels,strips=layout(width,height,kind)
    data=_window_pixels(hwnd,width,height,strips,pitch,rows)
    if len(data)!=pitch*rows*4:raise OSError('Incomplete game window read')
    raw=np.frombuffer(data,dtype=np.uint8).reshape(rows,pitch,4)
    return _canvas(raw,strips),pixels
