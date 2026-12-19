from paths import *
cases=[(0,'../split32'),(14,'h14'),(20,'../nominal32'),(28,'h28'),(30,'h30'),(40,'h40')]
with open('leak_check.csv','w',encoding='utf-8-sig',newline='') as o:
 w=csv.writer(o);w.writerow('h_um R1_MPa R2_MPa R3_MPa cycles slit_mg strips resolution_um open feed inject return total_mg_per_1000'.split())
 N=0
 for h,c in cases:
  if not Path(c,'slit3.csv').exists():continue
  dose,p=flow.run(c,10)
  rate=np.mean(p)*s*1.21e-4
  if h:N+=(h-last)*math.log(rate/prev)/(rate-prev)
  last,prev=h,rate
  for m in (8,16,32):
   g,d=strips(c,m)
   for tol in ([0,.1,.5] if m==32 else [0]):
    q,n,*parts=calc(g,d,tol)
    row=[h,*p,round(N),dose,32*m,tol,n,*parts,q+dose]
    w.writerow(row);print(row);o.flush()
