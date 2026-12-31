"""Late training of both pairs near the eastern altar."""
from sub_rapid import *
def quartet(s):
    z=Trial(s).run('WD'+'T'*10+'AAESS')
    if z.failed:return
    opts=[]
    for b,m in ((2,2),(3,2),(4,2),(2,3),(3,3),(4,3),(5,2)):
        q=z.copy().stat(b,m,z.pts-b-m,'RET').run('DSTSS')
        if q.failed:q=z.copy().stat(b,m,z.pts-b-m,'RET').run('WWEDSSSTSS')
        if q.failed:continue
        while q.mana<q.mx-85 and q.used[f.SOUTH,'E']<3 and not q.failed:q.run('E')
        for burn in [4,7,10,0]:
            v=q.copy().run('DDDDDS'+'E'*burn+'DDD')
            if v.failed:continue
            if v.mana<775:v.run('E')
            if v.mana<475:v.run('E')
            v.run('WDDD'+'T'*10+'AA')
            if v.failed:continue
            for add in [0,1,2,3]:
                for m2 in [3,4,5]:
                    w=v.copy().stat(b+add,m2,99,'TER')
                    if w.failed:continue
                    if w.mana<530:w.run('WWEESS')
                    w.run('AAAWWWTTWW')
                    if w.failed:continue
                    for path in ['EDDDTTAAAEESSSSSSA','DDDTTAAAEEESSSSSSA','EEDDDTTAAAESSSSSSA']:
                        t=w.copy().run(path)
                        if t.failed:continue
                        y=sub.consume(t)
                        if y and y.tails==4 and not y.failed:opts.append(y)
                        break
    return max(opts,key=lambda u:(u.burns+9)/(u.ticks+80),default=None)
class Late(Planner):
    def __init__(self,after=50,**opts):
        super().__init__(**opts);self.after=after
    def pick_late(self,s,rod,crit,hth):
        if s['RodentAffinity']>=self.after and s['CritterAffinity']<crit and s['EatThem']:
            y=quartet(s)
            if y and y.burns>=17:return y,'critters'
        return super().pick_late(s,rod,crit,hth)
