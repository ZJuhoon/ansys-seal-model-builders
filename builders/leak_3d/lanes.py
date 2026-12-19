import numpy as np,sys
for c in sys.argv[1:]:
 def r(s):return np.loadtxt(c+'/'+s+'.csv',delimiter=',')
 f=r('faces');p=r('press');g=r('gaps')
 print(c)
 for i in (3,4,5):
  s=f[:,1]==i
  for a in (p[s,2]<2,g[s,2]<0):
   a=a.reshape(16,32);print(i,np.where(a.all(axis=0))[0],a.sum(axis=1))
