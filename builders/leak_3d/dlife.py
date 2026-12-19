from pack import pack
exec(open('rlife.py',encoding='utf-8-sig').read().split('G=A')[0])
def getdata(h):
 if h<30:
  a=H.tolist().index(h)
  return mix(f0,F,A[a]),mix(f0,F,V[a])
 d=('ForceTest' if h<34 else 'Direct3')+'/h'+str(h)
 x=np.loadtxt(d+'/rates.csv',delimiter=',',skiprows=1)
 out=[]
 for j in range(len(x)):
  c=d+'/'+str(j+(18 if h<34 else 4))
  out.append(band(c)[1].mean(axis=1))
  x[j,2]=pack(c)
 return x,np.array(out)
hs=np.array([30,32,34,40])
D=[getdata(h) for h in hs]
def field(h,f):
 assert h<=40
 if f==f0:return mix(h,H,A),mix(h,H,V)
 return [mix(h,hs,np.array([mix(f,a[:,1],(a,b)[k]) for a,b in D])) for k in range(2)]
def score(h,f):
 a,b=field(h,f)
 if f==f0:return p(mix(f,F,b))
 return p(b)
def reset(h,f):
 if score(h,22000)<26.26:return None
 return root(f,22000,lambda x:score(h,x))
def run(col):
 n=0;h=0.;f=f0
 report=[]
 for j in range(10):
  mass=[];start=n
  if f==f0:
   L=H;aa=np.array([mix(f,F,a) for a in A])
  else:L=hs;aa=np.array([field(x,f)[0] for x in hs])
  while h<L[-1]:
   n+=1;h+=mix(h,L,aa)[4:7].mean()*.58153389*1.21e-4
   if h>L[-1]:print('out',n,h);return report
   mass.append(mix(h,L,aa)[col]/1000)
   if len(mass)>=1000 and sum(mass[-1000:])>=10:break
  t=reset(h,f) if h>=30 else None
  q=score(h,f)
  print('alarm',j+1,n,h,f,q,t,sum(mass[:1000]))
  if not t:return report
  report.append([j+1,n,n-start,h,f,q,t,t-f,field(h,t)[0][2],sum(mass[:1000])])
  if n-start==1000:break
  f=t
 return report
for col in (10,9,8):
 rows=run(col)
 np.savetxt('Direct3/events%d.csv'%col,rows,delimiter=',',header='event,N,deltaN,h,F_before,p_before,F_reset,deltaF,pack_after,mg_first1000',comments='')
