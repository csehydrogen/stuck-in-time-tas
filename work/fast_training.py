"""Offline practice options. Favor Heart and burn tails/rodents together."""
import tas_forest as f
def tails(s,weight=5):
    alt=f.eastfarm(s)
    if not alt or s['CritterAffinity']<4:return alt
    # Time cost of an edit is modest compared with returning to the bonfire.
    def value(z):
        return (weight*z.tails+z.burns+.25*z.used[(70,50),'T'])/(z.ticks+115)
    def burn(z,n):
        while z.burns+z.tails<n:
            y=z.copy().run('E')
            if y.failed:break
            z=y
        return z
    candidates=[alt]
    for h,b,m in [(8,2,2),(7,2,2),(6,2,2),(5,2,2),(5,3,2),(5,2,3),(5,4,2),(6,3,3)]:
        a=f.start(s,10,b,h,m)
        if not a:continue
        a.run('DDDDDDDDSEEWDDD'+'T'*10+'AA')
        if a.failed:continue
        for k in (h,h+2):
            z=a.copy().stat(99,4,k,order='ERT').run('WWEESSAAAWWWTTWW')
            if z.failed:continue
            two=z.copy().run('EEESSSSSSA')
            if not two.failed:candidates.append(burn(two,22))
            four=z.copy().run('E').go((70,50),'TT',f.MANA,'EE',f.FIRE)
            if not four.failed:candidates.append(burn(four,24))
    return max(candidates,key=value)
