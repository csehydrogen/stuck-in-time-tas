from neo_skip import *
a,p=prefix()
out=[]
for cap in (10,12,14,16,18,21):
 for sp in (5,7,8,9):
  Agile.cap=cap; Agile.opening=sp
  j=Agile(a,p)
  try:j.grow(220,420,380)
  except Budget:continue
  out.append((j.time,cap,sp))
  print('grow',cap,sp,int(j.time),flush=True)
for _,cap,sp in sorted(out)[:3]:
 Agile.cap=cap;Agile.opening=sp
 for b,h,s,m in [(220,420,380,760),(213,390,410,660),(220,408,385,640),(234,375,425,640)]:
  j=trial(a,p,Agile,b,h,s,m)
  if j:print('done',cap,sp,b,h,s,m,round(j.time,2),min(x['mana'] for x in j.checkpoints[5:]),flush=True)
