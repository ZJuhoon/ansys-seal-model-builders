from geometry import *
import sys,os,subprocess,csv
from pathlib import Path
import numpy as np
case=sys.argv[1]; N=int(sys.argv[2]); fine=int(sys.argv[3])
w=Path(case);w.mkdir(exist_ok=True)
f=open(w/'model.inp','w')
def out(*args):print(*args,file=f,sep=',')
out("""/FILNAME,seal
/TITLE,A22 360 deg solid - N mm MPa
/PREP7
ET,1,185
ET,2,170
KEYOPT,2,10,1
ET,3,174
KEYOPT,3,2,0
KEYOPT,3,4,0
KEYOPT,3,14,3
MP,EX,1,700
MP,PRXY,1,.42
MP,EX,2,215000
MP,PRXY,2,.3
MP,EX,4,206000
MP,PRXY,4,.30
MP,MU,3,.18
SHPP,ON""")
assert all(profiles[i]==profiles[j] for i,j in [(6223,59345),(6468,27691)])
assert (16,-22) in profiles[34314] and (11,24) in profiles[5129]
dz=float(entities['34908'].split(',')[-1].split(')')[0])
nodes={};el=0
def block(label,rs,bot,top,ts,mat,omit=lambda i,j:False):
 global el
 nr=len(rs)-1;nz=len(ts)-1
 arr={}
 def nd(i,j,k):
  slotted=label.startswith('RING')
  key=i,j,(k if slotted else k%N) if rs[i] else 0
  if key not in arr:
   r=rs[i];a=key[2]*math.tau/N;z=bot(r)*(1-ts[j])+top(r)*ts[j]
   if slotted and k in (0,N): a=math.asin(.06/r)*(1 if k==0 else -1)
   num=len(nodes)+1;arr[key]=num
   nodes[num]=[r*math.cos(a),r*math.sin(a),z]
   out('N',num,*['%.10f'%v for v in nodes[num]])
  return arr[key]
 out('TYPE',1);out('MAT',mat)
 start=el+1
 for i in range(nr):
  for j in range(nz):
   if omit(i,j):continue
   for k in range(N):
    b=[nd(i,j,k),nd(i+1,j,k),nd(i+1,j,k+1),nd(i,j,k+1)]
    t=[nd(i,j+1,k),nd(i+1,j+1,k),nd(i+1,j+1,k+1),nd(i,j+1,k+1)]
    if rs[i]==0:b=b[1:]+[b[0]];t=t[1:]+[t[0]]
    el+=1;out('EN',el,*b,*t)
 out('ESEL,S,ELEM,',start,el);out('CM',label,'ELEM');out('ALLSEL')
 def face(side,i0=0,i1=None):
  faces=[]
  for l in range(i0,(nz if side in 'io' else nr) if i1==None else i1):
   for k in range(N):
    if side in 'io':
     i=0 if side=='i' else nr
     q=[nd(i,l,k),nd(i,l,k+1),nd(i,l+1,k+1),nd(i,l+1,k)]
    else:
     j=0 if side=='b' else nz
     q=[nd(l,j,k),nd(l+1,j,k),nd(l+1,j,k+1),nd(l,j,k+1)]
    if side in 'ib':q=q[::-1]
    faces.append(q)
  return faces
 return face,nd,nr,nz
def flat(a):return lambda r:a
def V(r):return -abs(r-13.5)*.8
rings=[]
ts=[0,.035,.07,.105,.19,.33,.5,.67,.81,.895,.93,.965,1] if not fine else [i/29 for i in [0,1,2,3,4,5,7,10,14.5,19,22,24,25,26,27,28,29]]
rs=[11.020,11.15,11.65,12.65,13.20,13.5,13.80,14.35,15.35,15.85,16] if not fine else [11.020,11.15,11.5,12.5,13.25,13.5,13.75,14.5,15.5,15.85,16]
mid=len(rs)//2
for n,p in enumerate([5374,51600,27442]):
 points=profiles[p];z=points[2][1]+dz
 assert abs(z+16.45-5*n)<1e-6 and points[0][0]==11 and points[-1][0]==16 and len(points)==6
 rings.append(block('RING'+str(n+1),rs,lambda r:z+V(r),lambda r:z+5+V(r),ts,1))
def steel(label,rs,zs,mat):
 return block(label,rs,flat(zs[0]),flat(zs[-1]),[(z-zs[0])/(zs[-1]-zs[0]) for z in zs],mat)
zs=[-33,-28,-22,-19,-18.45]+[-18.45+j*(1 if fine else 1) for j in range(1,16 if fine else 16)]+[-2,1,6]
shaft=steel('SHAFT',[0,4,8,10,11],zs,2)
house=steel('HOUSING',[16,17,20,25,32],zs[2:-1]+[3.5],4)
p=profiles[6468]
support=block('SUPPORT',[p[0][0],12,13,13.5,14,15,p[-1][0]],flat(p[0][1]),lambda r:p[2][1]+V(r),[0,.35,.65,.85,1],4)
p=profiles[6223];a,b=p[0][0],p[-1][0];sl=(p[4][1]-p[0][1])/(13.5-a)
gland=block('GLAND',[a,12,p[2][0],13.5,p[5][0],15,b],lambda r:p[4][1]-abs(r-13.5)*sl,flat(4.5),[0,.12,.35,.60,.82,1],4,lambda i,j:j==4 and i in (2,3))
# set groove floor exactly to z=3.55
for i in [2,3,4]:
 for k in range(N):
  no=gland[1](i,4,k);nodes[no][2]=3.55;out('NMODIF',no,'','',3.55)
records=[]
def pair(id,c,t):
 global el
 out('R',id,'','',.5,-.0015)
 out('REAL',id)
 for typ,faces in [(2,t),(3,c)]:
  out('TYPE',typ);out('MAT',4 if typ==2 else 3)
  if typ==2:out('TSHAP,QUAD')
  for idx,q in enumerate(faces):
   el+=1;out('EN',el,*q)
   if typ==3:records.append([el,id,idx%N,idx//N,*q])
for i,(face,nd,nr,nz) in enumerate(rings):
 def cut(k):
  quads=[]
  for l in range(nr):
   for j in range(nz):
    q=[nd(l,j,k),nd(l+1,j,k),nd(l+1,j+1,k),nd(l,j+1,k)]
    quads.append(q if k==0 else q[::-1])
  return quads
 pair(21+i,cut(0),cut(N))
 pair(3+i,face('i'),shaft[0]('o'))
 pair(14+i,face('o'),house[0]('i'))
 for j in range(2):
  above=rings[i+1] if i<2 else gland
  m=above[2]//2
  pair(6+2*i+j,face('t',j*mid,(j+1)*mid),above[0]('b',j*m,(j+1)*m))
  if i==0:pair(12+j,face('b',1 if not j else mid,mid if not j else nr-1),support[0]('t',3*j,3*j+3))
def unique(faces):return sorted(set(sum(faces,[])))
out('ALLSEL')
fixed=[]
for obj in [shaft,house,support]:
 for n in unique(obj[0]('b')):
  out('D',n,'ALL');fixed.append(n)
for n in unique(gland[0]('i')):
 out('D',n,'UX');out('D',n,'UY')
# remove free spin only at 1 node per ring
for obj in rings:out('D',obj[1](mid,len(ts)//2,N//2),'UY')
top=gland[0]('t',0,2)+gland[0]('t',4,6)
def forces(faces,pres):
 fs={}
 for q in faces:
  a,b,c,d=np.array([nodes[n] for n in q])
  v=-pres*np.cross(c-a,d-b)/8
  for n in q:fs[n]=fs.get(n,0)+v
 return fs
pre=forces(top,1)
scale=-10200/sum(v[2] for v in pre.values())
inlet=forces(rings[0][0]('b',0,1)+shaft[0]('o',1,4)+support[0]('i'),20)
print(len(nodes),el,scale,sum(inlet.values()))
out("""FINISH
/SOLU
ANTYPE,STATIC
NLGEOM,ON
EQSLV,SPARSE
NROPT,FULL
AUTOTS,ON
LNSRCH,ON
PRED,OFF
NEQIT,50
CNVTOL,F,,.005,2
OUTRES,ALL,LAST
KBC,0""")
for n in pre:out('D',n,'UZ',-.08)
out('TIME,1\nNSUBST,2,120,1\nSOLVE')
for n,v in pre.items():
 out('DDELE',n,'UZ');out('F',n,'FZ',round(v[2]*scale,9))
out('TIME,2\nNSUBST,3,180,1\nSOLVE')
for n,v in inlet.items():
 for axis,x in zip('XYZ',v):
  if abs(x)>1e-7:out('F',n,'F'+axis,round(x,9))
out('TIME,3\nNSUBST,2,150,1\nSOLVE\nFINISH\nSAVE')
csv.writer(open(w/'faces.csv','w',newline='')).writerows(records)
csv.writer(open(w/'nodes.csv','w',newline='')).writerows([[k,*v] for k,v in nodes.items()])
np.savetxt(w/'fixed.txt',fixed,fmt='%d')
out("""/POST1
SET,LAST
*GET,TM,ACTIVE,0,SET,TIME
/COM,FINAL_TIME=%TM%
ALLSEL
ESEL,S,TYPE,,3
ETABLE,CPR,CONT,PRES
ETABLE,CST,CONT,STAT
*GET,NEC,ELEM,0,COUNT
*CFOPEN,press,csv
IE=0
*DO,II,1,NEC
IE=ELNEXT(IE)
*GET,PP,ELEM,IE,ETAB,CPR
*GET,SS,ELEM,IE,ETAB,CST
*VWRITE,IE,PP,SS
(F10.0,2(',',E16.8))
*ENDDO
*CFCLOS
ALLSEL
/OUTPUT,reactions,txt
PRRSOL,F
/OUTPUT
FINISH
/EXIT,NOSAVE""")
f.close()
exe=os.environ['AWP_ROOT252']+'/ansys/bin/winx64/ANSYS252.exe'
print(subprocess.call([exe,'-b','-smp','-np','4','-j','seal','-dir',str(w.resolve()),'-i','model.inp','-o','solve.out'],cwd=w,creationflags=subprocess.CREATE_NO_WINDOW))



