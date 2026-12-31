"""Pure marker matching on a caller-provided 1280x720 RGB array.
No screenshot, input or save access. Uses the existing local sprite reader.
"""
from functools import lru_cache
import numpy as np
from tas_ui import markers
from probe_ui import sprite

@lru_cache(None)
def _patches():
    table=markers()
    reference=table[3].astype(np.int16)
    coords=[]
    for other in table[:3]:
        distinct=np.max(abs(other[:,:,:3].astype(np.int16)-reference[:,:,:3]),axis=2)>55
        y,x=np.where((reference[:,:,3]>245)&distinct)
        idx=np.linspace(0,len(y)-1,100,dtype='int32')
        coords.extend(zip(y[idx],x[idx]))
    yy,xx=np.array(coords).T
    opaque=reference[:,:,3]>245
    opaque[:10,:]=False
    opaque[128:,:]=False
    y,x=np.where(opaque)
    return (yy*4+2,xx*4+238,reference[yy,xx,:3]), (y*4+2,x*4+238,reference[y,x,:3])

@lru_cache(None)
def _buttons():
    panel=np.asarray(sprite(127,3),dtype=np.int16)
    out=[]
    for j,idx in ((188,5),(126,7)):
        im=np.asarray(sprite(j,idx),dtype=np.int16)
        y,x=np.where((im[:,:,3]>245)&(panel[:,:,3]<10))
        out.append((y*4+2-32,x*4+238,im[y,x,:3]))
    return out

def detect(a):
    """None for gameplay/other endings. Returns a dict for unlocked frame 3.
    'settled' verifies both revealed buttons after the complete victory scroll.
    """
    a=np.asarray(a)
    if a.shape[:2]!=(720,1280):raise ValueError('Expected 1280×720 RGB')
    (ys,xs,c),(y,x,colors)=_patches()
    for off in (0,-1,1,-2,2):
        tops=(np.arange(-32,189,10,dtype='int32')[:,None]+np.array([0,-1,1,-2,2])).ravel()
        dif=np.abs(a[ys[None,:]+tops[:,None],xs[None,:]+off,:3]-c)
        errors=dif.reshape(len(tops),3,100,3).mean(axis=(2,3)).max(axis=1)
        for k in np.nonzero(errors<27)[0]:
            top=int(tops[k])
            if (np.abs(a[y+top,x+off,:3]-colors).max(axis=1)>43).mean()>.12:continue
            settled=abs(top+32)<=2 and all(
                (np.abs(a[by+top+32,bx+off,:3]-bc).max(axis=1)>45).mean()<.15
                for by,bx,bc in _buttons())
            return dict(top=top,left=236+off,settled=bool(settled))
    return None

def third_ending(a):
    return detect(a) is not None

if __name__=='__main__':
    # Numeric samples in memory only. Test each unlock frame and button state.
    for n in range(4):
        for top in (-32,18,128,178):
            for buttons in (False,True):
                scene=np.zeros((720,1280,3),dtype=np.int16)
                for j,q in ((188,5 if buttons else 0),(126,7 if buttons else 0),(127,n)):
                    im=np.asarray(sprite(j,q)).repeat(4,axis=0).repeat(4,axis=1)
                    yy,xx=np.where(im[:,:,3]>245)
                    mask=(0<=yy+top)&(yy+top<720)
                    scene[yy[mask]+top,xx[mask]+236]=im[yy[mask],xx[mask],:3]
                match=detect(scene)
                assert bool(match)==(n==3),(n,top,buttons,match)
                if match:assert match['settled']==(top==-32 and buttons),(n,top,buttons,match)
    print('32 synthetic scene checks passed')
