"""Test the impact of 10 negotiator levels with the shield merchant."""
import sub_deal as u,sub_throne as t,sub_castle_gold as g,random,sys
def run(label,n,seed):
    a=u.sim.load_checkpoint(n,label)
    rng=random.Random(seed)
    roll=lambda:round(rng.uniform(14,26))
    dur=0;last=''
    for i in range(180):
        v=u.fc.view(a)
        z,k=t.simple(v) if v.lv(u.CH,'T') or v.lv(u.A,'T')>=8 else u.fast(v)
        if i%10==0 or last!=k:print(i,k,round(dur),round(z.ticks/60),v.lv(u.CH,'T'),v.lv(u.A,'T'),v.lv(u.SHIELD,'R'),v.lv(u.CH,'R'),z.forge,z.health,z.used[u.A,'T'],flush=True)
        if k=='Stable':
            import rapid_finish
            pre=u.c._report(z);pre['_purchased_life']=z.used[u.LIFE,'E']
            q=rapid_finish.choose(a,pre)
            print('overall',q['final'],q['seconds'],dur+q['seconds']);break
        u.sim.city_xp(a,v.rows,z,roll,True)
        last=k;dur+=z.ticks/60
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
