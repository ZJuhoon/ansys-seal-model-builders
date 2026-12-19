exec(open('coupled.py',encoding='utf-8-sig').read().split('h=29.12487157')[0])
exec(open('assess.py',encoding='utf-8-sig').read().split('spring=')[0])
for i,(h,f) in enumerate([(29.12487157,11440.3127),(30.083297,12144.1249)]):
 B=A.copy()
 for k in (i,i+1):
  for j in (8+i,9+i):
   c='Extended/h'+['28.93','30','32'][k]+'/'+str(j+3)
   val=calc(*strips(c,64),0)
   print(c,val)
   B[k,j,8:11]=val[2:]
 G=A[:,:,3]+A[0,:,2]
 g=mix(f,F,mix(h,H,G))
 total=np.zeros(3)
 for _ in range(1000):
  f=np.interp(g,mix(h,H,G),F)
  h+=mix(f,F,mix(h,H,A[:,:,4:7])).mean()*.58153389*1.21e-4
  f=np.interp(g,mix(h,H,G),F)
  total+=mix(f,F,mix(h,H,B[:,:,8:11]))*.001
 print(total,h,f)
