"""Parse metadata in the installed game for TAS navigation and UI recognition."""
import struct
from pathlib import Path
from recorder.install_paths import GAME_DIR
d=(GAME_DIR/'data.win').read_bytes()
def u(p):return struct.unpack_from('<I',d,p)[0]
def i(p):return struct.unpack_from('<i',d,p)[0]
def s(p):return d[p:d.index(b'\x00',p)].decode('utf8','replace')
p=8
chunks={}
while p<len(d):
 name=d[p:p+4].decode()
 chunks[name]=p+8
 p+=8+u(p+4)
c=chunks['CODE']
def words(p,n):return [hex(u(k)) for k in range(p,p+4*n,4)]
def entries(c):return [u(c+x*4+4) for x in range(u(c))]
cc=entries(c)
def start(idx):
 p=cc[idx]
 return p+12+i(p+12)+u(p+16)
def end(idx):
 p=cc[idx]
 return p+12+i(p+12)+u(p+4)
v=chunks['VARI']
f=chunks['FUNC']
def variter():
 for p in range(v+12, f-8-19,20):
  yield s(u(p)),i(p+4),u(p+12),i(p+16)
def funciter():
 for p in range(f+4,f+4+12*u(f),12):
  yield s(u(p)),0,u(p+4),i(p+8)
names={}
for name,scope,n,addr in variter():
 for _ in range(n):
  names[addr]=name
  addr+=u(addr+4)&0x07ffffff
for name,scope,n,addr in funciter():
 for _ in range(n):
  names[addr-4]=name
  addr+=u(addr)&0x07ffffff
strings=entries(chunks['STRG'])
def disp(b,e):
 p=b
 while p<e:
  word=u(p)
  op=word>>24
  typ=(word>>16)&15
  para=struct.unpack_from('<h',d,p)[0]
  txt=names.get(p,'')
  extra=4 if p in names else 0
  if op in (0xc0,0xc1,0xc2,0xc3,0x84):
   if typ==0:txt=str(struct.unpack_from('<d',d,p+4)[0]);extra=8
   if typ==2:txt=str(i(p+4));extra=4
   if typ==6:txt=s(strings[u(p+4)]+4);extra=4
   if typ==15:txt=str(para)
  if op in (0xb6,0xb7,0xb8): txt=hex(p+4*para)
  if op==0x15:txt={1:'<',2:'<=',3:'==',4:'!=',5:'>=',6:'>'}.get(para>>8, '?')
  if op==0x99:txt=str(para)
  print(hex(p),f'{word:08x}',{0xc0:'push',0xc1:'local',0xc2:'glb',0xc3:'builtin',0x84:'int',0x45:'store',0x15:'cmp',0xb6:'br',0xb7:'bt',0xb8:'bf',0xbb:'pope',0xba:'pushe',0x99:'callv',0xd9:'call',0x0c:'+',0xd:'-',8:'*',9:'/',7:'conv',0x9c:'return'}.get(op,'?'),txt)
  p+=4+extra
import os,re,json
savepath=Path(os.environ['LOCALAPPDATA'])/'LoopOdyssey'/'LoopOdyssey_savedgame.save'
from bisect import bisect_right
sortedcc=sorted((start(j),j) for j in range(len(cc)))
def script_at(p):
 return sortedcc[bisect_right(sortedcc,(p,9999))-1][1]
def sname(j):
 return s(u(cc[j])).split('_gml_Object')[0].replace('gml_Script_','').replace('gml_Object_','')
def parts(nm):
 print(nm,', '.join(hex(p)[2:]+':'+str(script_at(p))+' '+sname(script_at(p)) for p,n in names.items() if n==nm))
import zlib,io,contextlib
def compact(b,e):
 stream=io.StringIO()
 with contextlib.redirect_stdout(stream):disp(b,e)
 out=[]
 for line in stream.getvalue().split('\n'):
  if not line.startswith("0x"):continue
  addr,_,op,*arg=line.split()
  if op not in ('conv',) and arg!=['-9']:
   out.append((addr[2:]+' ' if len(out)%9==0 else '')+('' if op in ['local','int','push','builtin'] else op+(':' if arg else ''))+' '.join(arg))
 print('\n'.join('  '.join(out[k:k+9]) for k in range(0,len(out),9)))
def show(j,limit=2500): compact(start(j),min(end(j),start(j+1) if start(j+1)>start(j) else end(j),start(j)+limit))
from collections import Counter,defaultdict
objs=[s(u(ptr)) for ptr in entries(chunks['OBJT'])]
room=entries(chunks['ROOM'])[-1]
layers=entries(u(room+88))
tileidx={u(p-4)&65535:objs[u(p-16)&65535].replace('o_WV_Element_','') for p,n in names.items() if n=='TileIndexToElementType' and start(1179)<p<start(1180) and (u(p-16)&65535)<len(objs)}
grid={(j%165,j//165):u(layers[14]+60+4*j)&65535 for j in range(165*105)}
world={pt:tileidx[t] for pt,t in grid.items() if t in tileidx and tileidx[t]!='Blocked'}
def path_info(A):
 x,y=61,51
 dirs={'left':(-1,0),'right':(1,0),'up':(0,-1),'down':(0,1)}
 for j,z in enumerate(A):
  if not isinstance(z,dict):continue
  typ=z['Type'].split('_')[-1]
  r=int(z['RepeatNumber'])
  if typ in dirs:
   dx,dy=dirs[typ];x+=dx*r;y+=dy*r
  else:
   yield j,(x,y),world.get((x,y),'?'),typ,r
   if typ=='Interact' and r%2 and (x,y) in [(65,45),(72,28)]:x,y=(72,28) if (x,y)==(65,45) else (65,45)
