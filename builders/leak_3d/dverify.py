exec(open('dlife.py',encoding='utf-8-sig').read().split('def run')[0])
print('initial',mix(f0,F[2:4],[pack('R326/h0/5'),pack('R326/h0/6')]))
with open('Direct3/verify.csv','w',newline='') as o:
 w=csv.writer(o);w.writerow('N,pressure,pack_start,pack_end,h_end,mg512,mg1024,mg2048'.split(','))
 for f in (16716.195,17483.074,18000,19000,20000,22000):
  h=32.14608;aa=np.array([field(x,f)[0] for x in hs]);mass=np.zeros(3)
  row=[f,score(h,f),mix(h,hs,aa)[2]]
  for i in range(1000):
   h+=mix(h,hs,aa)[4:7].mean()*.58153389*1.21e-4
   mass+=mix(h,hs,aa)[8:]*.001
  row.extend([mix(h,hs,aa)[2],h,*mass])
  w.writerow(row);print(np.round(row,4))
print('pre1',mix(f0,F[1:],np.array([pack('Comp/h30/10')]+[pack('Extended/h30/'+str(j)) for j in range(11,18)])))
