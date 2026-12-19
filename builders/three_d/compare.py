# coding: utf-8
import numpy as np,matplotlib,csv
from pathlib import Path
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path('./out/三维实体复算_10200N_20261218')
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':12,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False})
fig=plt.figure(figsize=(12,6.7))
fig.text(.08,.90,'10,200 N 预紧下，R3 上端接触带的周向压力',size=21,weight='bold',color='#163452')
fig.text(.08,.84,'取内唇最上方连续 3 排单元（宽 0.517 mm），每个扇区取三排中的最低压力。切口位于 0° / 360°。',size=11)
ax=fig.add_axes([.09,.21,.84,.51])
ax.axhline(26.29533,color='#ab3044',ls='--',label='二维参考 26.30 MPa')
with open(D/'原带位置逐扇区.csv','w',encoding='utf-8-sig',newline='') as f:
 t=csv.writer(f);t.writerow(['工况','编号','中心角近似值','上端第1排MPa','第2排MPa','第3排MPa','三排最小值MPa'])
 for c,l,col in [('split32','过盈 20 μm · 带切口','#087c73'),('nominal32','名义尺寸 · 带切口','#c06810'),('solid32','过盈 20 μm · 整环','#425995')]:
  a=np.loadtxt(c+'/faces.csv',delimiter=',');p=np.loadtxt(c+'/press.csv',delimiter=',')
  v=p[a[:,1]==5,1].reshape(-1,32)[-3:][::-1];y=v.min(axis=0)
  x=(np.arange(32)+.5)*360/32
  for i in range(32):t.writerow([c,i,x[i],*v[:,i],y[i]])
  ax.plot(x,y,'o-',label=l,color=col,ms=4)
ax.set(ylim=(5,32),xlim=(0,360),xticks=range(0,361,45),xlabel='扇区中心角（°）',ylabel='带内最低压力（MPa）')
ax.grid(alpha=.2);ax.legend(ncol=4,loc='lower center',bbox_to_anchor=(.5,1),frameon=False,fontsize=10)
fig.text(.09,.046,'压力取自三维接触单元。切口空隙本身没有内唇实体，邻近扇区的压力不能代表切口内有接触。',fontsize=10)
fig.savefig(D/'同位置压力对比.png',dpi=170)

