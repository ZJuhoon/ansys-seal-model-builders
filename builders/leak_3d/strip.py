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
 q=0
 for k in valid:
  x=g[:,k,0,None]+np.diff(g[:,k],axis=1)*(np.arange(4)+.5)/4
  for j,p in enumerate(PHASES):
   q+=evaluate(film,x.ravel(),np.repeat(d[:,k]/4,4),p,20e6)[1][0]*1140e9/g.shape[1]
 return q,len(valid)
for m in [4,12]:
 a,b=strips('../nominal32',m);x,y=strips('h40',m)
 for h in range(20,41,2):
  f=(h-20)/20
  print(m,h,calc(a*(1-f)+x*f,b*(1-f)+y*f,0))
