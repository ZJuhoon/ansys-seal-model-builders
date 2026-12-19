from pathlib import Path
import csv,sys,os,subprocess
import numpy as np
w=Path(sys.argv[1])
s=(w/'solve.out').read_text(errors='ignore')
assert 'RUN COMPLETED' in s and 'FINAL_TIME=3' in s.replace(' ','')
if 'plot' in sys.argv:
 (w/'plot.inp').write_bytes(Path('plot.inp').read_bytes())
 exe=os.environ['AWP_ROOT252']+'/ansys/bin/winx64/ANSYS252.exe'
 subprocess.run([exe,'-b','-smp','-np','2','-j','view','-dir',str(w.resolve()),'-i','plot.inp','-o','plot.out'],cwd=w,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
A=np.loadtxt(w/'press.csv',delimiter=',')
P={int(e):(p,stat) for e,p,stat in A}
nodes=np.loadtxt(w/'nodes.csv',delimiter=',')
faces=np.loadtxt(w/'faces.csv',delimiter=',',dtype=int)
assert len(P)==len(faces)
def lip(id):
 sel=faces[faces[:,1]==id]
 N=1+max(sel[:,2]);M=1+max(sel[:,3])
 assert len(sel)==N*M
 z=nodes[sel[:,4:]-1,3]
 edge=np.r_[z.min(axis=1)[::N],z.max()]
 assert abs(np.ptp(edge)-5)<1e-5 and min(np.diff(edge))>0
 val=np.array([max(0,P[e][0]) for e in sel[:,0]]).reshape(M,N)
 best=[]
 for i in range(M):
  ix=np.where(edge[i+1:]-edge[i]>=.49999)[0]
  if len(ix):
   j=i+1+ix[0];best.append((val[i:j,:].min(),i,j))
 b,i,j=max(best)
 dist=val[i:j].min(axis=0)
 mean=np.diff(edge)@val.mean(axis=1)/5
 print(id,mean,b,dist.max(),val.max(),edge[i],edge[j],val.mean(axis=1).round(2))
 return edge,val,mean,b,i,j,dist
if __name__=='__main__':
 for id in [3,4,5]:lip(id)


