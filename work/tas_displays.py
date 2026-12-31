"""Display geometry for the user-facing TAS. Physical pixels, including negative origins."""
import ctypes as c
from ctypes import wintypes as wt
_require_virtual=False
class _Monitor(c.Structure):
    _fields_=[('size',wt.DWORD),('bounds',wt.RECT),('work',wt.RECT),('flags',wt.DWORD),('name',wt.WCHAR*32)]
class _Device(c.Structure):
    _fields_=[('size',wt.DWORD),('name',wt.WCHAR*32),('label',wt.WCHAR*128),('flags',wt.DWORD),
              ('device_id',wt.WCHAR*128),('key',wt.WCHAR*128)]

def _devices(u,source=None):
    for i in range(64):
        v=_Device();v.size=c.sizeof(v)
        if not u.EnumDisplayDevicesW(source,i,c.byref(v),0):break
        yield v

def _geometry():
    u=c.WinDLL('user32')
    try:u.SetThreadDpiAwarenessContext(c.c_void_p(-4))
    except AttributeError:pass
    out=[]
    @c.WINFUNCTYPE(wt.BOOL,wt.HANDLE,wt.HDC,c.POINTER(wt.RECT),wt.LPARAM)
    def collect(h,dc,r,user):
        v=r.contents
        info=_Monitor();info.size=c.sizeof(info)
        if not u.GetMonitorInfoW(wt.HANDLE(h),c.byref(info)):return False
        out.append((info.name,(v.left,v.top,v.right-v.left,v.bottom-v.top)))
        return True
    if not u.EnumDisplayMonitors(0,0,collect,0) or not out:raise RuntimeError('Cannot enumerate attached screens')
    return sorted(out,key=lambda item:(item[1][2]*item[1][3],item[1][2],item[1][:2]==(0,0)),reverse=True)

def inventory():
    u=c.WinDLL('user32')
    adapters={v.name:v for v in _devices(u)}
    out=[]
    for name,rect in _geometry():
        ad=adapters.get(name)
        adapter=ad.label if ad else ''
        ids=[v.device_id.split('\\')[1] for v in _devices(u,name) if v.flags&1 and '\\' in v.device_id]
        virt=adapter.casefold()=='virtual display driver' or any(v.upper().startswith('MTT') for v in ids)
        out.append(dict(name=name,rect=rect,adapter=adapter,models=ids,virtual=virt))
    return out
def check_virtual_mode():
    """Reject mismatched Windows scaling before launching or touching a save."""
    selected=virtual_screen(inventory())
    x,y,width,height=selected['rect']
    if (width,height)!=(2560,1440):
        raise RuntimeError('Set the Virtual Display Driver to 2560 x 1440 in Windows Display settings')
    u=c.WinDLL('user32')
    u.MonitorFromPoint.restype=wt.HANDLE
    monitor=u.MonitorFromPoint(wt.POINT(x+width//2,y+height//2),0)
    dx=wt.UINT();dy=wt.UINT()
    if not monitor or c.WinDLL('shcore').GetDpiForMonitor(wt.HANDLE(monitor),0,c.byref(dx),c.byref(dy)):
        raise RuntimeError('Cannot check the virtual screen scale')
    if (dx.value,dy.value)!=(96,96):
        raise RuntimeError('Set Windows scaling to 100% on '+selected['name']+' (virtual screen)')
    return selected

def unpark_after_exit(park_xy):
    # Only release a pointer the TAS left at the virtual bottom right. The user
    # might have moved it already. Never displace it from a different position.
    if not park_xy:return False
    u=c.WinDLL('user32')
    try:
        views=inventory()
        x,y,w,h=virtual_screen(views)['rect']
        primary=next((s for s in views if not s['virtual'] and s['rect'][:2]==(0,0)),None)
        if not primary or tuple(park_xy) not in ((x+w-1,y+h-1),(x+w-2,y+h-2)):return False
        p=wt.POINT()
        if not u.GetCursorPos(c.byref(p)) or (p.x,p.y)!=tuple(park_xy):return False
        return bool(u.SetCursorPos(primary['rect'][2]//2,primary['rect'][3]//2))
    except (OSError,RuntimeError):
        return False

def virtual_mode():
    return _require_virtual
def select_virtual(enabled=True):
    global _require_virtual
    _require_virtual=bool(enabled)
def virtual_screen(screens):
    found=[v for v in screens if v['virtual']]
    if len(found)!=1:raise RuntimeError('Expected one active Virtual Display Driver screen, found '+str(len(found)))
    return found[0]
def displays():
    if not _require_virtual:return [r for _,r in _geometry()]
    screens=inventory()
    selected=virtual_screen(screens)
    return [selected['rect']]+[v['rect'] for v in screens if v is not selected]
def target():
    return displays()[0]
if __name__=='__main__':print('Screens in descending pixel count (x, y, width, height)',displays())
