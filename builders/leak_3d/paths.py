from results import *
from ray import get
def strips(c,m):
 pt,gap=get(c)
 u=(np.arange(m)+.5)/m
 a=pt[:,0,None,:]*(1-u[:,None])+pt[:,1,None,:]*u[:,None]
 b=pt[:,3,None,:]*(1-u[:,None])+pt[:,2,None,:]*u[:,None]
 return np.stack([gap(a),gap(b)],-1).reshape(48,-1,2)*.001,(b-a)[:, :,2].reshape(48,-1)*.001
film=Film('4370')
def calc(g,d,tol):
 valid=np.where(g.min(axis=(0,2))>tol*1e-6)[0]
 q=0.;phase=np.zeros(3)
 for k in valid:
  x=g[:,k,0,None]+np.diff(g[:,k],axis=1)*(np.arange(4)+.5)/4
  for j,p in enumerate(PHASES):
   phase[j]+=evaluate(film,x.ravel(),np.repeat(d[:,k]/4,4),p,20e6)[1][0]*1140e9/g.shape[1]
 return (sum(phase),len(valid),*phase)



