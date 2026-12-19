from pathlib import Path
import numpy as np,sys,csv
from phase_flow import Film,PHASES,RADIUS,CIRCUMFERENCE
import flow
exec(Path('results.py').read_text(encoding='utf-8-sig').split('def axial')[0])
exec(Path('paths.py').read_text(encoding='utf-8-sig').split('from results import *')[1])
spring=np.loadtxt('Comp/180006.csv',encoding="utf-8-sig",skiprows=1,delimiter=',')
for h in sys.argv[1:]:
 w=Path('R326/h'+h)
 with open(w/'rates.csv','w',newline='') as o:
  writer=csv.writer(o);writer.writerow('wear force stroke gland R1 R2 R3 slit q512 q1024 q2048'.split())
  for j,F in enumerate([10890.44,11343.43,11796.43,12246.0,12696.,13146.,13595.,14044.]):
   d=w/str(j+4)
   U=np.loadtxt(d/'disp.csv',delimiter=',')
   dose,p=flow.run(str(d),10)
   u=-U[U[:,0]>=26281,3].mean()
   q=[dose+calc(*strips(str(d),m),0)[0] for m in (16,32,64)]
   row=[h,F,2.1+.7*(F-10892)/3152,u,*p,dose,*q]
   writer.writerow(row);o.flush();print(row)



