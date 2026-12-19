import numpy as np
def get(c):
 r=lambda s:np.loadtxt(c+'/'+s+'.csv',delimiter=',')
 f=r('faces').astype(int);n=r('nodes')[:,1:];a=n+r('disp')[:,1:]
 ids=np.where((np.arange(len(n))>=18513)&(abs(np.linalg.norm(n[:,:2],axis=1)-11)<1e-5))[0]
 ang=np.mod(np.arctan2(n[ids,1],n[ids,0]),2*np.pi)
 shaft=a[ids[np.lexsort((np.round(ang,5),n[ids,2]))]].reshape(-1,32,3)
 faces=f[np.isin(f[:,1],[3,4,5]),4:]-1
 pt=a[faces[:,::-1]]

 def gap(x):
  z=x[...,2];j=np.clip(np.searchsorted(shaft[:,0,2],z)-1,0,len(shaft)-2)
  def pos(k):
   u=shaft[j,k];v=shaft[j+1,k]
   return (u+(v-u)*((z-u[...,2])/(v[...,2]-u[...,2]))[...,None])[...,:2]
  k=np.floor(np.arctan2(x[...,1],x[...,0])*16/np.pi).astype(int)%32
  u=pos(k);v=pos((k+1)%32);b=x[...,:2]
  return (np.cross(b,v-u)-np.cross(u,v))/np.linalg.norm(v-u,axis=-1)
 return pt,gap
if __name__=='__main__':
 for c in ['../split32','h14','../nominal32','h40','h80']:
  pt,gap=get(c);print(c,(gap(pt).reshape(48,32,4).min(axis=(0,2))[:6]*1000).round(2))

