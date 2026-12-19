# coding: utf-8
import sys,csv,zipfile,re,shutil,os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib import font_manager
import post
D=Path('./out/三维实体复算_10200N_20261218')
D.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':11,'axes.unicode_minus':False,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'text.color':'#123354'})
def process(case):
 w=Path(case)
 post.w=w
 post.faces=np.loadtxt(w/'faces.csv',delimiter=',',dtype=int)
 post.nodes=np.loadtxt(w/'nodes.csv',delimiter=',')
 post.P={int(e):(p,stat) for e,p,stat in np.loadtxt(w/'press.csv',delimiter=',')}
 g={int(e):(pen,gap) for e,pen,gap in np.loadtxt(w/'gaps.csv',delimiter=',')}
 r=[post.lip(id) for id in (3,4,5)]
 s=(w/'solve.out').read_text(errors='ignore')
 assert 'RUN COMPLETED' in s and 'FINAL_TIME=3' in s.replace(' ','') and re.search('NUMBER OF ERROR +MESSAGES ENCOUNTERED= +0',s)
 force=sum(float(line.split(',')[-1]) for line in open(w/'model.inp') if line.startswith('F,') and ',FZ,' in line)
 rf=float((w/'reactions.txt').read_text().strip().split()[-1])
 print(case,'RF',rf,'external',force,'res',rf+force)
 with open(w/'lip.csv','w',encoding='utf-8-sig',newline='') as stream:
  t=csv.writer(stream);t.writerow('单元,填料,扇区序号,轴向序号,初始z下界mm,初始z上界mm,单元接触压力MPa,状态,穿透mm,间隙mm'.split(','))
  for e,id,k,j,*q in post.faces:
   if id in (3,4,5):
    z=post.nodes[np.array(q)-1,3]
    t.writerow([e,'R'+str(id-2),k,j,min(z),max(z),*post.P[e],*g[e]])
 for id in [21,22,23]:
  se=post.faces[post.faces[:,1]==id]
  if len(se):
   print('slit',id,sum(post.P[e][1]>=2 for e in se[:,0]),len(se),np.min([g[e][1] for e in se[:,0]]),np.max([g[e][1] for e in se[:,0]]))
 print('pen',max(g[e][0] for e,id,*other in post.faces if id==5))
 return r
cases=sys.argv[1:]
result={c:process(c) for c in cases}
labels={'split32':'20 μm 过盈 · 带切口','nominal32':'名义尺寸 · 带切口','solid32':'20 μm 过盈 · 整环','full36':'36 分区 · 整环','test3d':'粗网格整环'}
with open(D/'三维压力对照.csv','w',encoding='utf-8-sig',newline='') as stream:
 t=csv.writer(stream);t.writerow('算例,工况,环,整带均压MPa,单元峰压MPa,共同带最小值MPa,共同带均值MPa,共同带最大值MPa,起点z_mm,终点z_mm,切口邻近首扇区MPa,末扇区MPa'.split(','))
 for c in cases:
  for k,(z,y,m,b,i,j,v) in enumerate(result[c]):
   t.writerow([c,labels[c],k+1,m,y.max(),b,v.mean(),v.max(),z[i],z[j],v[0],v[-1]])
def page(name,sub):
 f=plt.figure(figsize=(12,8))
 f.text(.065,.915,name,fontsize=21,weight='bold')
 f.text(.065,.86,sub,fontsize=11)
 return f
colors=['#167666','#c05a17','#334590','#744890']
with PdfPages(D/'三维实体结果.pdf') as pdf:
 f=page('R3 内唇    |    10,200 N 下的径向接触压力','介质 20 MPa    /    360° 三维实体    /    新件静态接触    /    虚线为原二维计算值 26.30 MPa')
 a=f.add_axes([.09,.25,.365,.52]);u=f.add_axes([.56,.25,.38,.52])
 for ax in [a,u]:
  ax.grid(alpha=.2);ax.axhline(26.29533,ls='--',color='#b64656',lw=1.6)
 for c,col in zip(cases,colors):
  z,y,m,b,i,j,v=result[c][2]
  a.step(z,np.r_[y.mean(axis=1),y[-1].mean()],where='post',color=col,lw=1.8,label=labels[c])
  u.plot((np.arange(len(v))+.5)*360/len(v),v,'o-',color=col,ms=3,lw=1.6)
 a.set(xlabel='初始轴向坐标 z（mm）',ylabel='周向平均接触压力（MPa）')
 u.set(xlabel='周向扇区中心角（°）',ylabel='共同带内最低压力（MPa）',xticks=[0,90,180,270,360])
 f.legend(loc='lower center',bbox_to_anchor=(.5,.105),ncol=4,frameon=False)
 f.text(.06,.05,'右图仅统计存在填料的接触单元。0° / 360° 为切口方向，是否跨缝密封需单独验证。',fontsize=11)
 f.savefig(D/'R3径向压力验证.png',dpi=170);pdf.savefig(f);plt.close(f)
 for c in cases:
  w=Path(c)
  f=page(labels[c]+'    |    三道内唇接触压力展开图','横轴为扇区角度，纵轴为初始轴向坐标（mm）。颜色为各实际接触单元平均压力，保留部分接触单元的平均压力。')
  for k,(z,y,m,b,i,j,v) in enumerate(result[c]):
   a=f.add_axes([.1,.12+k*.247,.68,.206])
   im=a.pcolormesh(np.linspace(0,360,len(v)+1),z,y,cmap='turbo',vmin=0,vmax=max(r[1].max() for r in result[c]))
   a.set_xticks([0,90,180,270,360]);a.set_ylabel('R'+str(k+1))
   f.text(.80,.21+k*.247,f'均压 {m:.2f} MPa\n峰压 {y.max():.2f} MPa',fontsize=11)
  f.colorbar(im,cax=f.add_axes([.94,.12,.012,.70]))
  f.savefig(D/(c+'_展开图.png'),dpi=165);pdf.savefig(f);plt.close(f)
  for idx,title in [(5,'内唇接触压力（MPa）'),(6,'整圈内唇接触压力（MPa）'),(1,'填料位移（mm）'),(2,'等效应力（MPa）'),(3,'三道填料实体网格'),(4,'密封组件剖切网格'),(0,'整圈位移（mm）')]:
   pic=w/f'seal00{idx}.png'
   f=page(title,labels[c]+'    /    MAPDL 2025 R2    /    载荷步 3    /    原始求解结果')
   ax=f.add_axes([.03,.038,.94,.79]);ax.imshow(plt.imread(pic));ax.axis('off')
   pdf.savefig(f);plt.close(f)


