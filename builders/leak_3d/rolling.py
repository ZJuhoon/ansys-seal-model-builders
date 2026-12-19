import csv,numpy as np
rows=list(csv.DictReader(open('leak_check.csv',encoding='utf-8-sig')))
for m,t in [(256,0),(512,0),(1024,0),(1024,.1),(1024,.5)]:
 d=[r for r in rows if int(r['strips'])==m and float(r['resolution_um'])==t]
 h,n,q=np.array([[float(r[k]) for k in ['h_um','cycles','total_mg_per_1000']] for r in d]).T
 x=np.arange(n[-1]+1)
 c=np.cumsum(np.interp(x,n,q)/1000)
 i=np.where(c[1000:]-c[:-1000]>=10)[0][0]+1000
 print(m,t,i,np.interp(i,n,h),c[i]-c[i-1000],c[i-1]-c[i-1001],np.interp(i-500,n,h))
 if m==1024 and t==0:
  print(h,n,q)
  with open('rolling.csv','w',newline='') as f:
   w=csv.writer(f);w.writerow(['cycle','wear_um','last_1000_mg'])
   for j in range(i-1100,i+501):w.writerow([j,np.interp(j,n,h),c[j]-c[j-1000]])
