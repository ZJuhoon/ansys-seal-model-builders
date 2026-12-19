from assess import strips,np
a=np.array([[strips('Extended/h%d/%d'%(h,j),64)[0]*1e6 for j in [11,12,13,17]] for h in [30,32]])
b=a[0]+.083297/2*(a[1]-a[0])
for g in [b[0]+(11431-11343.43)/453*(b[1]-b[0]),b[1]+(12144-11796.43)/449.57*(b[2]-b[1]),b[3]]:
 v=g.min(axis=(0,2));print(sum(v>0),v.max(),g.reshape(3,16,2048,2)[:,:,63,:].min(axis=(1,2)))
