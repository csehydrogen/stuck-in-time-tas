"""Alternative town orders and joint gold/speech loops. In-memory route model."""
import rapid_city as t,fast_city as fc,tas_city as c
from rapid_city import MINE,SEWER,SMITH,PRIEST,CAPORAL,PAWN,MANA,CITY_ALTAR,SAMURAI,VILLAGERS,NECRO
from math import ceil

def talk(v,pt,goal):
    left=max(1,ceil((7.5*goal*(goal+19)-v.xp(pt,'R'))/20))
    opts=[fc._speak(v,pt,goal)]
    # Simulate joining the priest/blacksmith/caporal visit to the pawn-shop trip.
    bases=t.town(v)
    if not bases and v.skills['ManaKill']>=1:bases=fc._town(v)
    for z in sorted(bases,key=lambda u:-u.heart-u.gold*.07-u.bank()*.0003)[:10]:
        if z.hp<.6:continue
        y=z.copy().go(PAWN,'E',CITY_ALTAR)
        if y.failed:continue
        for s in (6,10):
            b=y.copy().stats(h=99,s=s,order='ER')
            if b.failed:continue
            if b.gold>=12:c._shops(b,[MANA]*5)
            if b.failed:continue
            opts.append(c.advance(b,pt,'R',left))
    return c.best([u for u in opts if u],pt,'R')

class Policy:
    def __init__(self,mode):
        self.mode=mode
    def play(self,v,villager=16,early=True):
        v=fc.view(v)
        if v.skills['GhostVision'] or v.lv(SEWER,'E')<10:return t.play(v,villager,early)
        mode=self.mode
        mk=v.skills['ManaKill']
        if mode in (1,2,5,6,7,9,11,12) and mk<1:return talk(v,CAPORAL,10),'Caporal'
        if v.lv(SMITH,'R')<10:return talk(v,SMITH,10),'Forge'
        if mk<2:return talk(v,CAPORAL,10 if not mk else 21),'Caporal'
        if mode not in (1,4,7) and mk<3:return talk(v,CAPORAL,31),'Mana3'
        if v.skills['MaxHealth']<1:return talk(v,PRIEST,7),'Priest'
        if v.lv(SEWER,'E')<20:return fc._speak(v,SEWER,20,'E'),'Return sewer'
        extra=t.town(v)
        va=v.skills['VillagerAffinity']
        defgoal={1:12,2:16,3:17,4:17,5:17,6:17,7:16,8:20,9:17,12:19}.get(mode,17)
        if (v.skills['DefenseEfficiency']<defgoal and
                (mode in (1,2,3,5,7,8) and va>=5 or va>=villager or (v.lv(SAMURAI,'R')<12 and mode<10) or (mode==11 and va>=12))):
            opts=extra
            if not opts:opts=fc._defstart(v)
            z=fc._defense(v,opts,defgoal)
            if z:return z,'Samurai'
        if va<villager:
            y=t.burn(v,extra)
            if not y or y.ticks>65*60:
                y=t.burn(v,extra+[z for z in fc._town(v) if z.hp>.65]) or y
            if y:return y,'Town'
        if v.lv(SMITH,'R')<15:return talk(v,SMITH,15),'Forge'
        mg=5 if mode==6 else 4 if mode in (3,5,8,10,11,12) else 3
        if mk<mg:return talk(v,CAPORAL,[10,21,31,41,52][mk]),'Mana3'
        if mode in (1,2,7) and v.skills['DefenseEfficiency']<17:
            tz=fc._town(v)
            y=t.swamp(v,tz)
            if y and (y.used[NECRO,'R'] or y.used[(79,74),'T']):return y,'Swamp'
        return t.play(v,villager,early)
