from ten_hat import *
import sys
import time,random
a=tt.load_checkpoint(708,'tb0')
a['SkillsData']['Skills']['ManaKill']['Lvl']=int(sys.argv[1])
a['SkillsData']['Skills']['DefenseEfficiency']['Lvl']=int(sys.argv[2])
tot=0
rng=random.Random(124); t=time.time()
for i in range(55):
 v=fc.view(a)
 if v.skills['VillagerAffinity']>=14:break
 z=quick(v)
 if i%5==0:print(i,round(z.ticks/60,1),round(z.hp,1),z.heart,z.spirit,z.body,z.sword,z.used[ELDER,'T'],z.used[MINE,'T'],round(time.time()-t,2),flush=True)
 tot+=z.ticks/60
 tt.city_xp(a,v.rows,z,lambda:round(rng.uniform(14,26)),True)
print(tot,i,time.time()-t)
