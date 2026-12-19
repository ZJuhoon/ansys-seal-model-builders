import numpy as np,csv
from pathlib import Path
exec(Path('band.py').read_text(encoding='utf-8-sig').split('for c in [')[0])
globals().update(dict(np.load('R326/data.npz')))
def mix(x,X,Y):
 k=min(len(X)-2,max(0,np.searchsorted(X,x)-1));return Y[k]+(Y[k+1]-Y[k])*((x-X[k])/(X[k+1]-X[k]))
win=[(i,np.where(e-e[i]>=.49999)[0][0]) for i in range(16) if e[-1]-e[i]>.49999]
def p(v):return max(min(v[i:j]) for i,j in win)
def root(x,y,fn):
 for _ in range(40):
  m=(x+y)/2
  if fn(m)<26.26:x=m
  else:y=m
 return y
f0=root(11343,11797,lambda f:p(mix(f,F,V[0])))
G=A[:,:,3]+S
g=mix(f0,F,G[0])
print(f0,np.interp(f0,F,S),g,root(-14,0,lambda h:p(mix(-h,H,V[:,-1]))))
B=np.array([[band(('Restore' if h=='28.93' else 'ForceTest')+'/h'+h+'/'+str(i))[1].mean(1) for i in range(18,24)] for h in ['28.93','30','32']])
L=np.r_[14044,14500,15000,15500,16000,17000,18000]
B=np.concatenate([V[-3:,-1:],B],axis=1)
h=0;Q=[];rows=[];out=[]
for n in range(1,50000):
 f=np.interp(g,mix(h,H,G),F)
 h+=mix(f,F,mix(h,H,A[:,:,4:7])).mean()*.58153389*1.21e-4
 f=np.interp(g,mix(h,H,G),F)
 Q.append(mix(f,F,mix(h,H,A[:,:,8:]))*.001)
 if n>=1000:
  if n==1000:m=np.sum(Q,0)
  else:m+=Q[-1]-Q[-1001]
  if n%100==0 or any((m>=10)&(m-Q[-1]+Q[0 if n==1000 else -1001]<10)):
   v=mix(h,H,V);r=[n,h,f,p(mix(f,F,v)),p(v[-1]),*m]
   rows.append(r)
   for k in range(3):
    if m[k]>=10 and k not in out:
     out.append(k);ft=root(14044,18000,lambda x:p(mix(x,L,mix(h,H[-3:],B))))
     print(k,r,ft,ft-f,ft-14044)
  if len(out)==3:break
with open('R326/life.csv','w',newline='') as file:
 w=csv.writer(file);w.writerow('cycle wear_um force_N band_MPa band_at_14044N mg512 mg1024 mg2048'.split());w.writerows(rows)
