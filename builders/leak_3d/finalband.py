import csv
from band import *
forces=[10200,10300,10400,10500,10600,10700,10800,10890.44,11343.43,11796.43,12246,12696,13146,13595,14044,14500,15000,15500,16000,17000,18000,19000,20000,22000,24000,26000,28000,30000,32000,32500,33500]
with open('Restore/pressure.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('N common_min circum_avg best_sector R3_mean common_2893 common_30'.split())
 for j,F in enumerate(forces,3):
  vs=[]
  for h in ('28.93','30'):
   parent='Comp' if j<=10 else 'Extended' if j<=17 else 'ForceTest' if h=='30' and j<=27 else 'Restore' if j<=31 else 'FinishBand'
   c=Path(parent)/('h'+h)/str(j)
   if not (c/'press.csv').exists():break
   e,v=band(c);vs.append(v)
  if len(vs)<2:break
  v=vs[0]+(vs[1]-vs[0])*(29.12487157-28.93)/1.07
  row=[F,*measure(e,v),*[measure(e,x)[0] for x in vs]]
  w.writerow(row);print(np.round(row,3))

