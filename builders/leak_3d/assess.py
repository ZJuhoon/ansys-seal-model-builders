from pathlib import Path
import numpy as np,sys,csv
from phase_flow import Film,PHASES,RADIUS,CIRCUMFERENCE
import flow
exec(Path('results.py').read_text(encoding='utf-8-sig').split('def axial')[0])
exec(Path('paths.py').read_text(encoding='utf-8-sig').split('from results import *')[1])
spring=np.loadtxt('Comp/180006.csv',encoding="utf-8-sig",skiprows=1,delimiter=',')
for h in sys.argv[1:]:
 w=Path('Comp/h'+h)
 with open(w/'rates.csv','w',newline='') as o:
  writer=csv.writer(o);writer.writerow('wear force stroke gland R1 R2 R3 slit q512 q1024 q2048'.split())
  for j,F in enumerate([10200,10300,10400,10500,10600,10700,10800,10890.44]):
   d=w/str(j+3)
   U=np.loadtxt(d/'disp.csv',delimiter=',')
   dose,p=flow.run(str(d),10)
   u=-U[U[:,0]>=26281,3].mean()
   q=[dose+calc(*strips(str(d),m),0)[0] for m in (16,32,64)]
   row=[h,F,np.interp(F,spring[:,3],spring[:,0]),u,*p,dose,*q]
   writer.writerow(row);o.flush();print(row)

