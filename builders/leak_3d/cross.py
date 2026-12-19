from band import *
def field(c,j):
 e,v=band(Path(c)/'h28.93'/str(j));_,u=band(Path(c)/'h30'/str(j))
 return e,v+(u-v)*(29.12487157-28.93)/1.07
for c,j,d,k,l,r,col in [('Restore',31,'FinishBand',32,32000,32500,0),('Restore',21,'Restore',22,16000,17000,1),('Restore',22,'Restore',23,17000,18000,3)]:
 if col:
  def mixed(j):
   e,v=band(Path('Restore')/'h28.93'/str(j));_,u=band(Path('ForceTest')/'h30'/str(j))
   return e,v+(u-v)*(29.12487157-28.93)/1.07
  e,a=mixed(j);_,b=mixed(k)
 else:e,a=field(c,j);_,b=field(d,k)
 for x in np.linspace(0,1,1001):
  if measure(e,a+x*(b-a))[col]>=26.26:print('cross',col,l+x*(r-l));break
