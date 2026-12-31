from ten_town import *
import ten_town as ten
import ten_cycle as cy
WOLF2=(28,48)
BAT2=(36,48)
BAT3=(32,59)
WEST=(51,52)
WALT=(54,53)
WALT2=(40,53)
WESTFLY=(57,53)
FISH=f.FISH
class Full(Strong):
    def copy(self):
        z=super().copy();z.__class__=Full;return z
    def step(self,key):
        if key=='T' and self.pos in (BAT2,BAT3):
            return self.bat(key)
        super().step(key)
    def bat(self,key):
        n='FireBat'
        old=c.MOBS.get(n)
        c.MOBS[n]=(3000,2000,2,50,'',1)
        try:c.Run.step(self,key)
        finally:
            if old is None:del c.MOBS[n]
            else:c.MOBS[n]=old
        if not self.failed:
            self.mana=min(self.mx-1-.3*self.heart,self.mana+3000)
            self.burned['SpiritControl']+=50
def gather(v):
    for h in (1,2,3,4,5,6):
        for s in (3,4):
            z=Collect(v).go('WD'+'T'*10+'AASS')
            z.stats(b=99,s=s,h=h,order='RET').go('DSTSSEAAAATDDDDEE')
            if z.failed:continue
            for extra in (False,True):
                q=z.copy().go('DDD')
                if extra:q.go('SSSTWWW')
                q.go('DWWESSDDDDS')
                if q.failed:continue
                if q.mana<410:q.go('E')
                q.go('WDDD'+'T'*10+'AA').stats(b=99)
                if q.mana<650:q.go('WWEESS')
                q.go('AAAWWWTTWWEDDDTTAAAEEWWWW')
                if q.failed:continue
                q.__class__=Full
                yield q
def down(v):
    for q in gather(v):
        for sp in (4,5,6,7):
            y=q.copy().stats(s=sp,b=99,order='ET').go((66,46),'E',(71,44),'E',MINE,'TTT',FLY,'E',(52,48),'EEE',ELDER,'EEE')
            if y.failed:continue
            y.go((53,56),'TT',(52,58),'E',WALT).stats(b=99)
            if not y.failed:yield y
def westloop(v):
    for y in down(v):
        y.go(WEST,'T',(48,48),'EEE',(42,54),'TT',(44,54),'E',(43,54),'E',WALT2)
        if y.failed:continue
        for sp in (6,7,8,9):
            t=y.copy().stats(s=sp,b=99,order='ET')
            t.go((31,56),'E',(30,54),'T'*10)
            if t.failed:continue
            t.go((31,57),'EEE',(34,57),'EEE')
            if t.failed:continue
            for bat in (True,False):
                r=t.copy()
                if bat:r.go((32,47),'T',WOLF2,'T',BAT2,'T')
                r.go(WALT2).stats(b=99)
                if not r.failed:yield r
def townstart(v):
    for q in westloop(v):
        q.go(WESTFLY,'EEE')
        if q.failed:continue
        for fish in (False,True):
            y=q.copy()
            if fish:y.go(FISH,'T',(57,60),'EE')
            y.go(ELDER,'T',FLY,'EE',MINE,'E')
            if not y.failed:yield y
def quicktown(v):
    for q in down(v):
        y=q.copy().go(FISH,'T',(57,60),'TE',ELDER,'T',FLY,'EE',MINE,'E')
        if not y.failed:yield y
def prep_opts(v):
    pool=better(list(townstart(v))+list(quicktown(v)),lambda z:((z.body,z.spirit,z.heart,z.gold),z.hp*72+z.bank()-z.ticks*.09,z))
    for y in pool:
        z=y.copy().go(PRIEST,'T',VILLAGERS[0],'T',CITY_ALTAR)
        if z.failed:continue
        for s in (7,9,11):
            r=z.copy().stats(s=s,b=99,order='ET')
            r.go(VILLAGERS[1],'T',VILLAGERS[2],'T',VILLAGERS[3],'T',PAWN,'E',CITY_ALTAR)
            if not r.failed:yield r
def shop(v):
    opts=[]
    for y in prep_opts(v):
        for h in range(y.heart, min(8,y.heart+y.pts)+1):
            for s in range(y.spirit,min(14,y.spirit+y.pts-(h-y.heart))+1):
                z=y.copy().stats(b=99,h=h,s=s,order='ERT')
                if not z.failed:opts.append(z)
    return better(opts,lambda z:((z.heart,z.spirit,z.body),z.hp*85+z.bank()+z.gold*160-z.ticks*.1,z))
def ship(v):
    opts=[]
    for y in shop(v):
        if y.gold<78:continue
        for n in (3,4,5):
            if y.gold<12*n+42:continue
            z=ca.buy(y.copy(),[MANA]*n+[SWORD]+[LIFE]*((y.gold-12*n-42)//12)+[SHIELD,BOOTS])
            if z.failed or not z.boots:continue
            z.go(BEAST,'T',(94,55),'EEE',(96,55),'EE',(97,56),'EE',sw.CRIT,'T')
            if z.failed:continue
            z.go(EAST).stats(b=99).go(WOLF,'T',EAST).stats(b=99)
            if not z.failed:opts.append(z)
    return better(opts,lambda z:((z.heart,z.spirit,z.health),z.hp*115+z.body*280+z.mana+z.big*z.mx*.895-z.ticks*.12,z))
def drive(v):
    n=max(1,ceil((2175-v.xp(NECRO,'R'))/19))
    opts=[]
    partial=[]
    for r in ship(v):
        for bat1 in (True,False):
            a=r.copy()
            if bat1:a.go(BAT,'T')
            a.go(sw.EDGE,'T',sw.HY,'T')
            if a.failed:
                partial.append(a)
                continue
            a.heal(sw.HFLY)
            for bat in (True,False):
                y=a.copy()
                if bat:y.go(sw.B2,'T')
                y.go(sw.HY2,'T')
                if y.failed or y.hp<.5:partial.append(y);continue
                y.go((89,81),'EEE')
                if y.failed:partial.append(y);continue
                for barrel in (True,False):
                    z=y.copy()
                    if barrel:z.go((93,80),'E',(93,79),'E')
                    z.go(NECRO)
                    if z.failed:partial.append(z);continue
                    b=c.advance(z,NECRO,'R',n)
                    if b.used[NECRO,'R']:opts.append(b)
    if opts:return c.best(opts,NECRO,'R')
    return max(partial,key=lambda z:((z.used[sw.HY,'T']+z.used[sw.HY2,'T'])*20+len(z.keys)*.1-z.ticks*.001),default=None)

def install(i):
    legacy=sw.drive
    def move(v):
        a=drive(v)
        if a and a.used[NECRO,'R'] and i==1:return a
        b=legacy(v)
        opts=[r for r in (a,b) if r]
        good=[r for r in opts if r.used[NECRO,'R']]
        if good:return c.best(good,NECRO,'R')
        def mark(z):
            pts=sum(1 for (p,k),m in z.used.items() if m and k=='C' and p[1]>=70)
            return ((z.used[sw.HY,'T']+z.used[sw.HY2,'T'])*14+pts+4*z.used[sw.B2,'T']+4)/(z.ticks+120)
        return max(opts,key=mark,default=None)
    sw.drive=move
