from neo_skip import *
a,p=prefix()
for cap in (13,16,19):
 Agile.cap=cap;Agile.opening=8
 for b,h,s,books in [(236,320,350,1160),(236,350,375,960),(236,410,390,960),(226,370,400,940),(222,340,395,910),(210,310,360,1220),(220,420,380,1050),(235,425,360,1250),(240,445,390,900),(240,490,400,960)]:
    z=trial(a,p,Agile,b,h,s,books)
    if z:print(cap,b,h,s,books,round(z.time,2),round(z.checkpoints[1]['at'],1),z.nch,z.heals,int(z.m),flush=True)
