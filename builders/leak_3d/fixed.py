import numpy as np,csv
A=np.array([np.loadtxt('Comp/h'+i+'/rates.csv',delimiter=',',skiprows=1) for i in ['28.93','30','32']])
H=A[:,0,0];F=A[0,:,1]
for col,q28 in [(9,6.61),(10,7.1167),(8,7.87)]:
 def at(h,j,k):return np.interp(h,H,A[:,j,k])
 def q(h,j):
  if h<28.93:return np.interp(h,[28,28.93],[q28,A[0,0,col]])
  return at(h,j,col)
 def rate(h,j):return np.mean([at(h,j,k) for k in [4,5,6]])*.58153389*1.21e-4
 h=28.;n=30201;j=0;out=[]
 while j<8:
  mass=[];start=h
  while h<32:
   n+=1;h+=rate(h,j);mass.append(q(h,j))
   if len(mass)==1000:print("window",j,sum(mass)/1000)
   if len(mass)>=1000 and sum(mass[-1000:])>=10000:break
  print(col,n,round(h,4),F[j],np.round([q(h,k) for k in range(8)],2))
  ok=[k for k in range(j+1,8) if q(h,k)<10 and q(h+500*rate(h,k),k)<10]
  out.append([col,n,h,F[j],sum(mass[-1000:])/1000, 10500 if j==0 else 0])
  if not ok:break
  j=3 if j==0 else ok[0]
 with open('Comp/fixed%d.csv'%col,'w',newline='') as file:csv.writer(file).writerows(out)

