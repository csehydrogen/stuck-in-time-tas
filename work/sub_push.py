"""Timing-aware castle training. Run offline on an in-memory checkpoint."""
from sub_throne import *
import sub_throne as t
def simple(v):
    if v.lv(CH,'T')<10:return t.simple(v)
    z,k=u.simple(v)
    if k!='Chancellor':return z,k
    raw=[y for y in u.candidates(v) if not y.failed]
    raw+=list(u.shielded(v))
    if v.lv(CH,'R')>=11:raw+=list(gold.options(v))
    y=t.fast(v,raw)
    if y and (y.used[CH,'T']+2)*(z.ticks+120)>(z.used[CH,'T']+2)*(y.ticks+120):
        if y.heart>=3 and y.bank()>680 and (v.lv(CH,'C')<9 or v.lv(ALT,'C')<8):
            a=y.copy().go(ALT)
            if not a.failed:
                y=a
                for _ in range(min(5,y.pts)):
                    x=y.copy().go('T')
                    if x.failed:break
                    y=x
        return y,k
    return z,k
if __name__=='__main__':
    import sys
    demo(int(sys.argv[2]),int(sys.argv[3]),60,simple if int(sys.argv[4]) else t.simple,sys.argv[1],step=2)
