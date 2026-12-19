exec(open('reset.py',encoding='utf-8-sig').read().split('print(T)')[0])
def sim(h,f):
 G=A[:,:,3]+A[0,:,2]
 g=mix(f,F,mix(h,H,G))
 m=[];first=None
 for i in range(1,2001):
  f=np.interp(g,mix(h,H,G),F)
  h+=mix(f,F,mix(h,H,A[:, :,4:7])).mean()*.58153389*1.21e-4
  if h>32:break
  f=np.interp(g,mix(h,H,G),F)
  m.append(mix(f,F,mix(h,H,A[:,:,8:11]))*.001)
  if i==1000:first=np.sum(m,axis=0)
  if i>=1000 and sum(x[-1] for x in m[-1000:])>=10:break
 return i,h,f,first
h=29.12487157;f=10200;n=31657
with open('Reset957/events.csv','w',newline='') as o:
 w=csv.writer(o);w.writerow('event cycle wear_um before_N before_MPa target_N add_N stroke_mm mg512 mg1024 mg2048'.split())
 for j in (1,2):
  t=threshold(h,f);d,b,u,M=sim(h,t)
  row=[j,n,h,f,pressure(h,f),t,t-f,np.interp(t,F,A[0,:,2]),*M];print(row);w.writerow(row)
  print('immediate',mix(t,F,mix(h,H,A))[10])
  if j==2:
   for a in F[F>t]:print(a,sim(h,a)[-1])
  h=b;f=u;n+=d
