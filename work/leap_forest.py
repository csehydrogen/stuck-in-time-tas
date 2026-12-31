"""Offline-only alternate Scarecrow training. Does not read save files.
Run python -B leap_forest.py to simulate fixed pilot seed 124.
"""
from rapid_burn import pick_late as baseline, test, replay, rf
from tas_forest import SC

def east_sc(s):
 """Skip the key, cross the first pair of critters at full movement cost,
 take the barrel potion and reach the scarecrow from the eastern side.
 """
 opts=[]
 for b,m in [(2,2),(3,2),(4,2),(3,3),(4,3),(2,3),(5,2),(2,4),(1,4),(1,3)]:
  z=rf.stream(s,b,m)
  if not z:continue
  for path in ('DDDDDDWWWW','DDDDDSEEWDWWWW', 'DDDDDDDDSEEWDDD'+'T'*10+'AA','DDDDDDDDSEEWDDD'+'T'*8+'AA'):
   y=z.copy().run(path)
   if y.failed:continue
   for m2 in (3,4):
    for h in (1,2,6) if y.pos==(70,55) else [0]:
     v=y.copy()
     if v.pos==(70,55):v.stat(b,m2,h,'ERT').run('WWEESSAAAWWWWW')
     else:v.run('W')
     if v.failed:continue
     v.go('EEE',(67,46)).stat(b,m2,99,'ERT').go((66,46),'E',(60,46))
     if v.failed:continue
     for pre in (0,1,2,3):
      u=v.copy()
      if pre:u.go(SC,'E'*pre,(60,46))
      u.go('EEE',SC)
      if not u.failed:
       q=rf.hold(u,10-pre)
       if q.trained:opts.append(q)
 return min(opts,key=lambda v:(v.ticks+70)/v.trained,default=None)

def pick_late(s,rod=55,crit=22,hth=10):
 if s['RodentAffinity']>=18 and s['EatThem'] and s['HandToHand']<hth:
  q=east_sc(s)
  if q is not None:return q,'scarecrow'
 return baseline(s,rod=rod,crit=crit,hth=hth)

if __name__=='__main__':
 test(planner=pick_late)
