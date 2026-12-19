import numpy as np,sys
g=np.logspace(-25,20,3000)
stress=18933.59*g*(1+(8.85102926087*g)**.28)**(-.73/.28)
t=(np.arange(150)+.5)/150
f=(t*np.exp(np.interp(np.log(stress[:,None]*t),np.log(stress),np.log(g)))).mean(axis=1)
def run(c,m=8):
 def read(name):return np.loadtxt(c+'/'+name+'.csv',delimiter=',')
 D=read('disp')[:,1:]
 A=[]
 for j in range(1,4):
  b=np.loadtxt(c+'/slit%d.csv'%j,delimiter=',',skiprows=1)
  b=b[np.lexsort((b[:,3],b[:,2]))].reshape(11,17,5)
  b[:,:,3]+=D[b[:,:,0].astype(int)-1,2]
  A.append(b)
 A=np.array(A)
 x=A[0,:,0,2]
 v=(np.arange(m)+.5)/m
 B=A[:,:-1,None,:,:]+np.diff(A,axis=1)[:,:,None,:,:]*v[None,None,:,None,None]
 valid=B[...,4].min(axis=(0,3))>0
 dz=np.diff(B[...,3],axis=-1)
 a=B[...,:-1,4,None]+np.diff(B[...,4],axis=-1)[...,None]*v
 a=np.maximum(a,1e-10)*.0005
 lo=np.full(valid.shape,-85.);hi=0.
 for _ in range(48):
  mid=(lo+hi)*.5
  dp=(np.exp(np.interp(mid[...,None,None]-np.log(2*a*a),np.log(f),np.log(stress)))/a*dz[...,None]*.001/m).sum(axis=(0,3,4))
  lo,hi=np.where(dp<20e6,mid,lo),np.where(dp<20e6,hi,mid)
 Q=(np.exp(mid)*valid*np.diff(x)[:,None]).sum()*.001/m
 F=read('faces').astype(int);P=read('press');N=read('nodes')
 ps=[]
 for j in [3,4,5]:
  r=F[:,1]==j
  L=np.ptp(N[F[r,4:]-1,3],axis=1)
  ps.append(np.average(np.maximum(P[r,1],0),weights=L))
 print(c,m,'mg',Q*1140*8e9,'width_mm',sum(np.diff(x)*valid.mean(axis=1)),'MPa',ps,'mean',np.mean(ps))
 return Q*1140*8e9,ps
for c in (sys.argv[1:] if __name__=="__main__" else []):
 for m in (4,10):run(c,m)


