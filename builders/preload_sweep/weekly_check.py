from pathlib import Path
exec(Path('analysis.py').read_text(encoding='utf8').split('from matplotlib import pyplot')[0])
F=np.unique(np.r_[np.arange(8000,10891),force[-1]])
h=np.arange(501)*.05
V=np.array([[np.interp(h,[z for z,g in grid],[g[i,j] for z,g in grid]) for i in range(4)] for j in [0,3,4]])
def val(k,idx,f):
 j=np.clip(np.searchsorted(loads,f)-1,0,2)
 return V[k,j,idx]+(V[k,j+1,idx]-V[k,j,idx])*(f-loads[j])/(loads[j+1]-loads[j])
def run(start,idx):
 lock=np.interp(start,force,stroke)+val(0,idx,start)
 t=np.zeros(len(start));pos=idx.copy();f=start.copy()
 for i in range(501):
  for n in range(6): f=np.interp(lock-val(0,pos,f),stroke,force)
  go=(val(2,pos,f)>=22)&(pos<500)
  if not np.any(go):break
  t+=go*1.2/(wearfactor*val(1,pos,f))
  pos+=go
 return t,pos
t,pos=run(F,np.zeros(len(F),dtype=int))
t2,pos2=run(np.full_like(F,force[-1]),pos)
for j in [np.argmax(t),-1,2200,np.argmax(np.minimum(t,t2))]:
 print(F[j],val(2,0,F)[j],t[j],t2[j],h[pos[j]],h[pos2[j]],1.21e-7*t[j]/168)
