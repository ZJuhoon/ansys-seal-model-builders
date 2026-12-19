from pathlib import Path
import csv,numpy as np
exec(Path('band.py').read_text(encoding='utf-8-sig').split('for c in [')[0])
F=np.array([10200,10890.44,11343.43,11796.43,12246,12696,13146,13595,14044])
H=np.array([0,14,20,28,28.93,30,32])
S=np.r_[1.949744,2.10,2.10+.7*(F[2:]-10892)/3152]
V=[];A=[]
for i,h in enumerate(['0','14','20','28','28.93','30','32']):
 if i<4:
  c=['../split32','h14','../nominal32','h28'][i];dirs=[c]+['R326/h'+h+'/'+str(j) for j in range(4,12)]
  data=np.loadtxt('R326/h'+h+'/rates.csv',delimiter=',',skiprows=1)
  u=np.loadtxt(c+'/disp.csv',delimiter=',')
  mean=[]
  for k in (3,4,5):
   f=np.loadtxt(c+'/faces.csv',delimiter=',').astype(int);p=np.loadtxt(c+'/press.csv',delimiter=',');n=np.loadtxt(c+'/nodes.csv',delimiter=',')
   m=f[:,1]==k
   mean.append(np.average(p[m,1].clip(0),weights=np.ptp(n[f[m,4:]-1,3],axis=1)))
  q=[.41,.016,.0025,[7.37,7.87,7.117]][i]
  data=np.vstack([[H[i],10200,S[0],-u[u[:,0]>=26281,3].mean(),*mean,0,*np.broadcast_to(q,(3,))],data])
 else:
  dirs=['Comp/h'+h+'/'+str(j) for j in (3,10)]+['Extended/h'+h+'/'+str(j) for j in range(11,18)]
  data=np.vstack([np.loadtxt('Comp/h'+h+'/rates.csv',delimiter=',',skiprows=1)[[0,7]],np.loadtxt('Extended/h'+h+'/rates.csv',delimiter=',',skiprows=1)])
 assert np.allclose(F,data[:,1])
 V.append([band(d)[1].mean(axis=1) for d in dirs]);A.append(data)
 if not i:e=band(c)[0]
V=np.array(V);A=np.array(A)
np.savez('R326/data.npz',A=A,V=V,H=H,F=F,S=S,e=e)
