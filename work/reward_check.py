"""Exercise the installed local game's reward bytecode. No writes to game files or Steam.
Uses game.py to address local instructions and names. Supply completed-action inputs;
stub display, combat scheduling, character state, inventory/skill consumers, Steam.
Record grants, not inferred net combat costs. Stop on unsupported instructions.
"""
from game import *
from random import Random
import operator,math
rng=Random(44)
tread={0xc0,0xc1,0xc2,0xc3,0x84}
cmp={1:operator.lt,2:operator.le,3:operator.eq,4:operator.ne,5:operator.ge,6:operator.gt}
binary={12:operator.add,13:operator.sub,8:operator.mul,9:operator.truediv}
gameglobals={'LoopCounter':100,'TutorialIsActive':False}
noop={'GetPlayerDefense','GetDefenseValue','SetNextActionInList','SetFamiliarity','GetTilePosX','GetTilePosY','UnlockStory','SetAlternateStartGraphic','ChangeElementGraphicIndex','LaunchTuto3','GetTileFamiliarityLevel','GetAttackValue'}
def reset(way=5,friend=5,haspwd=1,escaped=1,amount=0):
 global entities, inventory, grants
 inventory=Counter();grants=Counter()
 entities=defaultdict(dict)
 entities[129]={'Attributes':dict(FirefliesEaten=amount,FirefliesInteracted=0,HasPassword=haspwd,EscapedLoop=escaped)}
 entities[198]={'Skills':dict(ManaKill=dict(Lvl=way),FireflyFriend=dict(Lvl=friend))}
 entities[217]={'Weapon':'Sword'}
 entities[250]={'IsRepeatLastOn':0,'FamiliarityIncrementAfterVisit':20,'CurrentTimeMana':0,'CurrentMaxTimeMana':60000}
def method(ctx,name,args):
 if name=='GetTileActionInfos':return run(377,ctx,args)
 if name in ('InfosGatheringInstructions','DepleteTileInstructions','ChancelorIsSaved','ChancelorIsKilled'):
  if ctx.get(name): return run(ctx[name],ctx,args)
  assert name=='InfosGatheringInstructions' or any(ctx is entities[o] for o in [6,139,187,188,66,289]),name
  return
 if name=='GetTileFamiliarityLevel':return ctx.get('talklvl',0) if args[0]==308 else 0
 if name=='GetAttackValue':return 1 if entities[217]['Weapon'] else 0
 if name=='ForgeWeapon':grants['Forge']+=args[0];return 0
 if name=='IsItemInInventory':return inventory[args[0]] if len(args)>1 and args[1]=='quantity' else inventory[args[0]]>0
 if name=='AddItemToInventory':
  item,qty=args
  if inventory[item]+qty<0:return False
  inventory[item]+=qty;grants[objs[item][6:]]+=qty
  return True
 if name in ('IncreasePlayerAttribute','IncreaseSkill'):
  key,amount=args;grants[key]+=amount;return
 if name=='SetPlayerHealth':grants['HP']+=args[0];return
 if name in noop:return 0
 raise ValueError((name,args))
def run(j,ctx,args=(),stop=None):
 loc={'argument'+str(k):v for k,v in enumerate(args)}
 stack=[];chain=[];pop=stack.pop;push=stack.append
 def addr(obj):return obj if isinstance(obj,dict) else entities[obj]
 pc=start(j)
 stop=stop or end(j)
 for step in range(4000):
  if pc==stop:return
  assert start(j)<=pc<stop,(j,hex(pc),hex(stop))
  at=pc;w=u(at);op=w>>24;tag=(w>>16)&15;imm=struct.unpack_from('<h',d,at)[0];n=names.get(at)
  pc+=8 if n else 4
  if op in tread:
   if tag==15:push(imm)
   elif tag==6:push(s(strings[u(at+4)]+4));pc+=4
   elif tag==2:push(i(at+4));pc+=4
   elif tag==0:push(struct.unpack_from('<d',d,at+4)[0]);pc+=8
   elif tag==5:
    if imm==-6:push(n)
    else:
     if imm==0:
      a=pop();owner=addr(pop() if a==-9 else a)
     elif imm in (-15,-7):owner=loc
     elif imm==-5:owner=gameglobals
     elif imm==-1:owner=ctx
     else:raise ValueError((hex(at),n,imm))
     assert n in owner,(hex(at),n,imm,list(owner));push(owner[n])
   else:raise ValueError((hex(at),n,tag))
  elif op==0x45:
   if imm==0:
    if tag==2:
     val=pop();assert pop()==-9;owner=pop();owner[n]=val;continue
    a=pop();owner=addr(pop() if a==-9 else a)
   elif imm==-1:owner=ctx
   elif imm in (-7,-15):owner=loc
   else:raise ValueError((hex(at),n,imm))
   owner[n]=pop()
  elif op==0x15:
   b=pop();a=pop();push(cmp[(w>>8)&255](a,b))
  elif op in (0xb6,0xb7,0xb8):
   if op==0xb6 or bool(pop())==(op==0xb7):pc=at+imm*4
  elif op==0x9e:pop()
  elif op==0x9d:return
  elif op==0x9c:return pop()
  elif op==0xba:
   a=pop();a=pop() if a==-9 else a;chain.append(ctx);ctx=addr(a)
  elif op==0xbb:ctx=chain.pop()
  elif op==0x99:
   fn=pop();own=pop();params=[pop() for _ in range(imm)]
   push(method(own,fn,params))
  elif op==0xd9:
   params=[pop() for _ in range(imm)]
   if n=='@@This@@':push(ctx)
   elif n=='steam_set_achievement':grants['trigger_'+params[0]]+=1;push(0)
   elif n=='event_inherited':push(0)
   elif n=='string':push(str(params[0]))
   elif n=='clamp':push(max(params[1],min(params[0],params[2])))
   elif n=='random_range':push(rng.uniform(*params))
   elif n=='round':push(round(params[0]))
   else:raise ValueError((hex(at),n,params))
  elif op==0x86:
   if imm==0:push(stack[-1])
   elif imm==4:stack.extend(stack[-2:])
   else:raise ValueError((hex(at),hex(w)))
  elif op in binary:
   b=pop();a=pop();push(binary[op](a,b))
  elif op==0x11:push(-pop())
  elif op==0x12:push(not pop())
  elif op==7:pass
  else:raise ValueError((hex(at),hex(w),n))
 raise ValueError('step limit')
def action():
 return dict(Deplete=-1,Cost=88,Attack=0,AttackSpeed=100,Heart=0,Spirit=0,Body=0,TimeManaGain=0,GainsPlayerXp=0,GainsLife=0,GainsItem=dict(Name=0,Number=1,NumberLeft=0),GainsSkill=dict(Name=0,Quantity=0),SellItem=dict(Name=0,Number=1,Currency=111,Price=0),LogMessage='')
def tile(c,info=None,dep=None):
 e=dict(Type='Empty',Interacting=action(),Speaking=action(),Fighting=action(),Crossing=action(),IsDead=0,NbrOfTimesTalked=0,OriginalTileGraphicIndex=0,InfosGatheringInstructions=info,DepleteTileInstructions=dep)
 if c:run(c,e,stop=min(end(c),start(c+1))-4 if start(c+1)<end(c) else end(c))
 return e
def testactions(e,seq,cap=60000):
 global grants
 events=[]
 for ch in seq:
  act={'T':276,'E':177,'R':308}[ch]
  grants=Counter()
  gm=entities[250];gm.update(CurrentTimeMana=0,CurrentMaxTimeMana=cap)
  checked=run(377,e,[act])
  attack=checked['Attack'];cost=checked['Cost']
  run(1164,gm,[e,act],stop=0x2d89dc)
  grants['mana']=gm['CurrentTimeMana']
  events.append(dict(action=ch,attack=attack,cost=cost,grants={k:v for k,v in grants.items() if v},dead=e['IsDead'],left=e['Interacting']['GainsItem']['NumberLeft']))
 return events
def pair():
 ch=tile(133,135,136);ch['ChancelorIsSaved']=134;entities[28]=ch
 victim=tile(1383,None,1385);victim['ChancelorIsKilled']=1384;entities[289]=victim
 ass=tile(856,None,858);ass['ChancelorIsKilled']=857;entities[66]=ass
 return ass,ch,victim
def flies(size=3,eat=5):
 f=tile(1466,1467,1468)
 if size<3:run({1:282,2:124}[size],f)
 f['EatThemLevel']=2*eat
 return f
def demo():
 reset();ass,ch,victim=pair()
 print('assassin',testactions(ass,'TTT'))
 print('chancellor',testactions(ch,'TTT'))
 inventory[283]=1
 print('amulet',testactions(ch,'EEE'))
 for j,inf,dep in [(795,796,797),(1099,1100,1101),(1045,None,1046)]:
  reset();e=tile(j,inf,dep)
  print(e['Type'],testactions(e,'TTT'))
 for seq in ['EETEEE','TEETTT','EEEEEE','TTTTTT']:
  reset();print(seq,testactions(flies(),seq))
 reset();a,ch,victim=pair()
 print('street',testactions(victim,'TTT'))
 reset();a,ch,victim=pair();run(857,a)
 print('late',testactions(a,'TT'))
 reset();e=tile(None,333,334);e['CrystalIsBroken']=1
 print('slug',testactions(e,'EEE'))
def extras():
 for j,level in [(1488,12),(998,12),(1063,15),(1053,70)]:
  reset();inventory[111]=12;inventory[165]=1
  e=tile(j,j+1,j+2);e['talklvl']=level
  print(e['Type'],testactions(e,'TTEE' if j!=1053 else 'TRT'))
if __name__=='__main__':extras()
