"""Simulate only the eastern route between Password and Sewer."""
import sub_spring as spring, sub_east as u,fast_city as fc,tas_chain_test as tt,random,sys
label=sys.argv[1];key=int(sys.argv[2])
for method in sys.argv[3:]:
    mod=__import__(method)
    a=tt.load_checkpoint(key,label)
    rng=random.Random(124)
    roll=lambda:round(rng.uniform(14,26))
    fc._paths.clear()
    t=0
    for i in range(25):
        v=fc.view(a)
        if v.lv(u.SEWER,'E')>=10:break
        z=mod.sewer(v)
        tt.city_xp(a,v.rows,z,roll,True)
        t+=z.ticks/60
        print(i,z.used[u.SEWER,'E'],z.heart,z.body,z.spirit,round(z.ticks/60),round(t),z.pos,z.failed,flush=True)
    print(method,i,t,flush=True)
