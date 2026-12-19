import numpy as np
def pack(c):
 n=np.loadtxt(c+'/nodes.csv',delimiter=',')[:18513,1:].reshape(3,-1,3)
 u=np.loadtxt(c+'/disp.csv',delimiter=',')[:18513,3].reshape(3,-1)
 a=[]
 for i in (0,2):
  r=np.hypot(*n[i,:,:2].T)
  z=n[i,:,2]+.8*abs(r-13.5)
  mask=np.abs(z-(z.min() if i==0 else z.max()))<1e-5
  rr=np.unique(r.round(5))
  assert mask.sum()==363
  a.append(np.trapz([u[i,mask&(r.round(5)==x)].mean()*x for x in rr],rr)*2/(rr[-1]**2-rr[0]**2))
 return a[0]-a[1]
if __name__=='__main__':
 for c in ['R326/h0/5','R326/h0/6','ForceTest/h32/22']:print(c,pack(c))
