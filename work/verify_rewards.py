import reward_check as g
from game import *
import csv
events=[]
def track(case,e,seq,cap=60000):
 rows=g.testactions(e,seq,cap)
 for ix,r in enumerate(rows):
  events.append([case,ix+1,r['action'],r['dead'],r['left'] if 'fireflies' in case else '',r['cost'],r['attack'],json.dumps(r['grants'],sort_keys=True)])
 return [r['grants'] for r in rows]
for way in [0,5]:
 g.reset(way=way);ass,ch,victim=g.pair()
 assert track(f'assassin, Way {way}',ass,'T'*10)==[dict(Gold=10,playerXp=5000,**({'mana':100*way} if way else {}))]+[{'Gold':10}]*9
 rewards=track(f'castle chancellor, Way {way}',ch,'T'*130)
 assert rewards==[dict(playerXp=9000,BodyControl=120,**({'mana':180*way} if way else {}))]*130
 assert ch['IsDead']
 assert track('without amulet',ch,'E')==[{}]
 g.inventory[283]=1
 assert track('amulet after 130 fights',ch,'EEE')==[dict(RoyalKey=1,Amulet=-1),dict(RoyalKey=1),dict(RoyalKey=1)]
 assert track('castle after key exchange',ch,'T'*5)==rewards[:5]
 g.reset(way=way);ass,ch,victim=g.pair()
 assert track('street chancellor',victim,'TTT')[1:]==[{},{}]
 assert track('assassin after chancellor death',ass,'TT')==[{},{}]
 g.reset(way=way);ass,ch,victim=g.pair()
 assert track('empty castle',ch,'TT')==[{},{}]
 for pwd,esc in [(1,1),(0,1),(1,0),(0,0)]:
  g.reset(way=way,haspwd=pwd,escaped=esc)
  z=track(f'guard, password {pwd}, escaped {esc}, Way {way}',g.tile(795,796,797),'TTT')
  assert z==([dict(BodyControl=20,playerXp=4000,**({'mana':80*way} if way else {}))]*3 if pwd and esc else [{}]*3)
 g.reset(way=way)
 z=track(f'queen, Way {way}',g.tile(1099,1100,1101),'T'*8)
 base={'mana':15000+100*way,'playerXp':5000}
 assert z==[dict(**base,SpiritControl=400,BloodFireQueen=1)]+[base]*7
 assert track('queen, mana cap 3500',g.tile(1099,1100,1101),'TTT',3500)[-1]['mana']==3500
 z=track('fire bat',g.tile(1045,None,1046),'TTT')
 assert z[0]['mana']==3000+40*way and z[1:]==[{},{}]
g.reset()
e=g.tile(None,238,239);g.run(236,e,stop=start(238)-4)
e.update(ExtraAttribute={'FightingFamiliarityLvl'+str(k):2000 for k in range(1,5)},FightingFamiliarityXp=2000)
cap=track('caporal',e,'TTTTTT')
assert [r.get('playerXp',0) for r in cap]==[1000,2000,4000,8000,0,0]
for size in [2,3]:
 for lvl in range(6):
  g.reset(friend=lvl)
  seq='E'*(size-1)+'T'+'E'*6
  assert track(f'fireflies {size}, XP, Friend {lvl}',g.flies(size),seq)[size:]==[dict(playerXp=(1+lvl)*75)]*6
  g.reset()
  seq='T'+'E'*(size-1)+'T'*12
  assert track(f'fireflies {size}, heal, Eat {lvl}',g.flies(size,lvl),seq)[size:]==([{'HP':2} if lvl else {}]*12)
 for ch in 'ET':
  g.reset()
  assert track(f'fireflies {size}, control {ch}',g.flies(size),ch*(size+3))[size:]==[{}]*3
 g.reset(amount=10)
 assert track(f'fireflies {size}, eating limit reached',g.flies(size),'T'+'E'*(size-1)+'TT')[-1]=={}
g.reset()
assert track('fireflies with no eat skill',g.flies(3,0),'EETEE')[-1]=={'playerXp':450}
g.reset();e=g.tile(None,333,334);e['CrystalIsBroken']=1
assert track('slug with crystal broken',e,'EEE')==[{'Slug':1}]*3
for j,level,tag,price in [(1488,12,'HP',2),(998,12,'DefenseEfficiency',1),(1063,15,'Forge',5),(1053,70,'FoundLove',0)]:
 for lvl in [level-1,level]:
  g.reset();g.inventory[111]=12;g.inventory[165]=1
  e=g.tile(j,j+1,j+2);e['talklvl']=lvl
  seq='TTEEE' if j!=1053 else 'TRT'
  z=track(e['Type']+f' Speak {lvl}',e,seq)
  assert (tag in z[seq.index('R' if j==1053 else 'E')])==(lvl==level)
  if j!=1053:
   assert z[1]=={}
   if lvl==level and j==1063:assert z[3]==dict(Gold=-6,Forge=.1) and z[-1]=={}
   if lvl==level and j==998:assert z[2]==dict(Gold=-1,DefenseEfficiency=50)
   if lvl==level and j==1488:assert z[2]==dict(Gold=-2,HP=4)
   if lvl==level:assert z[2]['Gold']==-price
  elif lvl==level:assert z[-1]=={'trigger_HEARTBREAK':1}
g.reset();e=g.tile(630,631,632);g.inventory[169]=1;g.entities[217]['Shield']=0
assert track('demon',e,'TT')[-1]=={}
g.entities[217].update(Weapon=151,Shield=27)
assert track('demon, switched gear after kill',e,'T')==[{'trigger_WOODONLY':1}]
print('Tests passed',len(events),'completed actions',len(set(x[0] for x in events)),'labels')
with Path('../outputs/Stuck-in-Time-reward-tests.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['Isolated test / build 8499478','Action #','Input','IsDead flag after','Fireflies counter after','Base cost','Attack','Reward calls / mana credited before action costs / achievement signal only']);w.writerows(events)
