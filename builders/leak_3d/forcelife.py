import numpy as np,csv
A=np.array([np.loadtxt('ForceTest/h'+h+'/rates.csv',delimiter=',',skiprows=1) for h in ['30','32']])
with open('ForceTest/test.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('force stroke h_end q_start q512 q1024 q2048'.split())
 for a,b in zip(*A):
  h=30.115538875;M=np.zeros(3)
  for i in range(1000):
   v=a+(b-a)*(h-30)/2
   M+=v[8:11]/1000
   h+=v[4:7].mean()*.58153389*1.21e-4
  assert h<=32
  row=[a[1],a[2],h,a[-1]+(b[-1]-a[-1])*.115538875/2,*M]
  print(np.round(row,3));w.writerow(row)

