from pathlib import Path
import numpy as np
def band(c):
 r=lambda s:np.loadtxt(str(c)+'/'+s+'.csv',delimiter=',')
 f=r('faces').astype(int);p=r('press');n=r('nodes')
 assert np.all(f[:,0]==p[:,0])
 m=f[:,1]==5
 z=n[f[m,4:]-1,3]
 edge=np.r_[z.min(axis=1)[::32],z.max()]
 v=np.maximum(0,p[m,1]).reshape(16,32)
 return edge,v
def measure(e,v):
 w=[v[i:j] for i in range(16) for j in range(i+1,17) if e[j]-e[i]>=.49999]
 return [max(x.min() for x in w),max(x.mean(axis=1).min() for x in w),max(x.min(axis=0).max() for x in w),np.diff(e)@v.mean(axis=1)/5]
for c in ['../split32','Comp/h28.93/3','Comp/h28.93/6','Extended/h28.93/17','Extended/h30/17']+['ForceTest/h30/'+str(i) for i in range(18,28)]:
 print(c,np.round(measure(*band(c)),3))

