import sys,numpy as np
from post import *
for id in [5]:
 z,y,m,b,i,j,v=lip(id)
 print('end',y[-3:].min(axis=0).round(2))
 print('min_common',v.round(2))
 print('max of local',np.array([max([min(yy[j:l]) for j in range(len(yy)) for l in range(j+1,len(yy)+1) if z[l]-z[j]>=.49999]) for yy in y.T]).round(2))
 print('peak entire',y.max(axis=0).round(2))
