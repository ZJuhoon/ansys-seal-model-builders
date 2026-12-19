import numpy as np,csv
A=np.array([np.loadtxt('ForceTest/h'+h+'/rates.csv',delimiter=',',skiprows=1) for h in ['30','32']])
with open('ForceTest/scan.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('force_N valid_cycles h_at_1000_um mg512 mg1024 mg2048 alarm512 alarm1024 alarm2048'.split())
 for a,b in zip(*A):
  h=30.115538875;M=[];H=[]
  while h<32:
   v=a+(b-a)*(h-30)/2
   h+=v[4:7].mean()*.58153389*1.21e-4
   if h>32:break
   H.append(h);M.append(v[8:11]/1000)
  if len(H)<1000:print(a[1],len(H),H[-1],np.sum(M,axis=0));w.writerow([a[1],len(H)]);continue
  C=np.vstack([np.zeros(3),np.cumsum(M,axis=0)])
  alert=[]
  for v in (C[1000:]-C[:-1000]).T:
   j=np.where(v>=10)[0]
   alert.append(int(j[0]+1000) if len(j) else '')
  row=[a[1],len(H),H[999],*C[1000],*alert]
  print(row)
  if a[1]==15500 and alert[-1]:print('event',H[alert[-1]-1])
  w.writerow(row)
