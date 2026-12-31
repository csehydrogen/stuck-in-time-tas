"""Image-only recognition. No access to game memory. Pixel units use 1280 x 720."""
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image
import subprocess as sp
ROOT=Path(__file__).resolve().parent
def normalize(im):
    return np.asarray(im.convert('RGB').resize((1280,720),Image.Resampling.NEAREST),dtype=np.int16)
def state(im):
    a=normalize(im) if not isinstance(im,np.ndarray) else im
    flags=[]
    for cx in [870,900,960]:
        roi=a[685:707,cx-11:cx+11]
        r,g,b=roi.transpose(2,0,1)
        amber=((r-g>19)&(g-b>16)).sum()
        gray=((g>=78)&(g<117)&(abs(r-b)<15)&(abs(g-b)<10)).sum()
        if gray<45 or not 37<=g.mean()<=137 or 31<amber<62:return 'unknown'
        flags.append(amber>=62)
    if any(flags):return 'toggle'
    for top in (4,26):
        r,g,b=a[top:top+22:2,945:998:2].transpose(2,0,1)
        if (g<39).sum()<27 or ((g>=43)&(g<=80)).sum()<53 or (abs(r-b)>25).sum()>120:return 'unknown'
    r,g,b=a[37:264:3,1010:1115:4].transpose(2,0,1)
    if ((((g-r)>20)&(g>90)&(g<150))|(((r-g)>20)&(r>90)&(r<150))).mean()>.42:return 'menu'
    reg=np.concatenate([a[657:679,749:758].reshape(-1,3),a[644:676,826:834].reshape(-1,3)])
    r,g,b=reg.T
    if ((g>=73)&(g<125)&(abs(g-b)<20)).mean()>.80:return 'ready'
    if ((g>=27)&(g<57)&(abs(g-b)<14)&(abs(r-b)<14)).mean()>.80:return 'busy'
    return 'unknown'
def ref_frame(sec):
    ff=next((ROOT/'recordlab_deps/imageio_ffmpeg/binaries').glob('ffmpeg-*.exe'))
    src=ROOT.parent/'outputs/Ending3-pilot-1440p60.mp4'
    buf=sp.check_output([ff,'-loglevel','error','-nostdin','-ss',str(sec),'-i',src,'-frames:v','1','-vf','scale=1280:720','-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(buf,dtype=np.uint8).reshape(720,1280,3).astype('int16')
def sample(a,box=(345,135,1090,633),w=75,h=47):
    x,y,r,b=box
    return np.asarray(Image.fromarray(a[y:b,x:r].astype('uint8')).convert('L').resize((w,h),Image.Resampling.BOX),dtype=np.int16)
if __name__=='__main__':
    for s in (2,20,24,29,35,51,77,101,103,104,105,106,107,109,110,115,124,155):
        a=ref_frame(s)
        print(s,state(a),*[round(a[y:y+35,x:x+80].mean()) for x,y in [(1160,610),(560,350),(750,650),(640,555),(530,580)]])

@lru_cache(None)
def refs():
    with np.load(ROOT/'tas_calibration.npz') as z:return dict(z)
def match(a):
    feature=sample(a,w=62,h=49)
    score,k=min((float(abs(feature-arr).mean()),label) for label,arr in refs().items())
    return k if score< (4.7 if k in ('cleared','tutorial') else 9.8) else 'unknown'
@lru_cache(None)
def title_refs():
    with np.load(ROOT/'tas_title.npz') as z:return dict(z)
def title_type(im):
    if match(im)!='menu':return 'unknown'
    feature=np.stack([sample(im,box=(552,y,732,y+24),w=70,h=10) for y in (334,485,533)])
    score,which=min((abs(feature-ref).mean(),k) for k,ref in title_refs().items())
    return which if score<4.5 else 'unknown'
@lru_cache(None)
def markers():
    from probe_ui import sprite
    return [np.asarray(sprite(127,n),dtype=np.int16)[:136] for n in range(4)]
def third_ending(a):
    # Compare only distinctive opaque patches from the three unlocked icons.
    # Screen objects are drawn at 2352, y+980 in a 2560x1440 viewport.
    table=markers()
    m=table[3]
    # Require the patches distinguishing *each* alternate outcome. A
    # comparison against just frame 2 also matched an incomplete ending.
    coords=[]
    for alt in table[:3]:
        yy,xx=np.where((m[:,:,3]>246)&(np.abs(m[:,:,:3]-alt[:,:,:3]).max(axis=2)>55))
        if len(yy)<32:return False
        sel=np.linspace(0,len(yy)-1,32,dtype='int32')
        coords.extend(zip(yy[sel],xx[sel]))
    yy,xx=np.array(coords).T
    colors=m[yy,xx,:3]
    for left in (1059,1058,1060):
        roi=a[:,xx+left,:3]
        for q in range(0,586,80):
            y=np.arange(q,min(585,q+80))[:,None]+yy[None,:]
            d=np.abs(roi[y,np.arange(len(xx)),:]-colors).reshape(len(y),3,32,3)
            for i in np.nonzero(d.mean(axis=(2,3)).max(axis=1)<22)[0]:
                patch=a[q+i:q+i+len(m),left:left+m.shape[1],:3]
                mask=m[:,:,3]>246
                if (np.abs(patch-m[:,:,:3]).max(axis=2)[mask]>35).mean()<.065:return True
    return False
