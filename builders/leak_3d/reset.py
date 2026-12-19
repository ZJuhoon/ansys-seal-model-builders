from pathlib import Path
import numpy as np,csv
exec(Path('band.py').read_text(encoding='utf-8-sig').split('for c in [')[0])
T=measure(*band('../split32'))[0]
A=[];V=[]
for h in ['28.93','30','32']:
 A.append(np.vstack([np.loadtxt(p+'/h'+h+'/rates.csv',delimiter=',',skiprows=1) for p in ['Comp','Extended']]))
 vv=[]
 for j in range(3,18):
  e,v=band( ('Comp' if j<11 else 'Extended')+'/h'+h+'/'+str(j));vv.append(v)
 V.append(vv)
A=np.array(A);V=np.array(V);H=A[:,0,0];F=A[0,:,1]
def mix(x,X,Y):
 k=min(len(X)-2,max(0,np.searchsorted(X,x)-1));return Y[k]+(Y[k+1]-Y[k])*((x-X[k])/(X[k+1]-X[k]))
def pressure(h,f):return measure(e,mix(f,F,mix(h,H,V)))[0]
def threshold(h,f):
 for l,r in zip(F[:-1],F[1:]):
  if r<=f:continue
  l=max(f,l)
  for x in np.linspace(l,r,51):
   if pressure(h,x)>=T:
    for _ in range(18):
     m=(l+x)/2
     if pressure(h,m)>=T:x=m
     else:l=m
    return x
   l=x
def run(h,f):
 a=mix(f,F,A.transpose(1,0,2))
 q=[];M=None
 while h<32:
  h+=mix(h,H,a)[4:7].mean()*.58153389*1.21e-4
  if h>32:break
  q.append(mix(h,H,a)[8:11]*.001)
  if len(q)==1000:M=np.sum(q,axis=0)
  if len(q)>=1000 and sum(x[2] for x in q[-1000:])>=10:break
 return len(q),h,M
print(T)
h=29.12487157;n=31657;f=10200
for i in range(4):
 t=threshold(h,f)
 print('event',n,h,f,pressure(h,f),t)
 with open('Reset957/check%d.csv'%i,'w',newline='') as o:
  w=csv.writer(o);w.writerow('N MPa m512 m1024 m2048 n h'.split())
  for x in sorted(list(F[F>f])+([t] if t else [])):
   d,b,M=run(h,x)
   print(round(x,1),round(pressure(h,x),3),np.round(M,3),d,round(b,3))
   w.writerow([x,pressure(h,x),*M,d,b])
 if not t:break
 d,h,M=run(h,t);n+=d;f=t
 if M[-1]>=10:break
