from pathlib import Path
import numpy as np,sys
for c in sys.argv[1:]:
 w=Path(c)
 nodes=np.loadtxt(w/'nodes.csv',delimiter=',')[:,1:]
 u=np.loadtxt(w/'disp.csv',delimiter=',')[:,1:]
 fp=np.loadtxt(w/'faces.csv',delimiter=',',dtype=int)
 pn=np.loadtxt(w/'gaps.csv',delimiter=',')
 pr=np.loadtxt(w/'press.csv',delimiter=',')
 assert np.all(fp[:,0]==pn[:,0]) and np.all(fp[:,0]==pr[:,0])
 fz=[int(t.split(',')[1]) for t in (w/'model.inp').read_text().splitlines() if t.startswith('F,') and ',FZ,-' in t and float(t.split(',')[3])<-4]
 print(c,'allpen',max(pn[:,1]),'gland',u[np.array(fz)-1,2].mean())
 for id in (3,4,5,21,22,23):
  sl=fp[:,1]==id
  if not np.any(sl):continue
  print(id,'maxpen',max(pn[sl,1]),'minGap',min(pn[sl,2]),'closed',np.sum(pr[sl,2]>=2),'of',sl.sum())
  if id>20:
   indices=fp[sl,4:].ravel()-1
   bank={tuple(np.round(nodes[n,[0,2]],6)):n for n in np.where(np.abs(nodes[:,1]+.06)<1.e-7)[0]}
   # across each ring, take opposing face nodes from adjacent target element IDs
   conn={int(l.split(',')[1]):[int(i)-1 for i in l.split(',')[2:]] for l in open(w/'model.inp') if l.startswith('EN,')}
   pairs=[]
   for row in fp[sl]:
    e=row[0];other=conn[e-int(sl.sum())][::-1]
    for n,m in zip(row[4:]-1,other):
     assert np.allclose(nodes[n]-nodes[m],[0,.12,0])
     pairs.append((n+1,m+1,*nodes[n,[0,2]],.12+u[n,1]-u[m,1]))
   vals=np.unique(pairs,axis=0)
   print('relative y',vals[:,-1].min(),vals[:,-1].max())
   np.savetxt(w/f'slit{id-20}.csv',vals,delimiter=',',header='nodeA,nodeB,x0,z0,deltaY_mm',comments='')

