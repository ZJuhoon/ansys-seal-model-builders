from assess import strips,np
for h in [28.93,30,32]:
 for j in [11,12,13,17,20,23]:
  c=('Extended' if j<18 else 'ForceTest')+'/h'+str(h)+'/'+str(j)
  if h==28.93 and j>17:continue
  g=1000000*strips(c,64)[0]
  v=g.min(axis=(0,2));k=v.argmax()
  print(h,j,sum(v>0),round(v[k],4),k,np.where(v>0)[0][::7],g.reshape(3,16,2048,2)[:,:,k,:].min(axis=(1,2)).round(3))
