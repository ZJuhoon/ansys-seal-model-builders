import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as p
p.rcParams['font.sans-serif']=['Microsoft YaHei']
a=np.loadtxt('ForceTest/scan.csv',delimiter=',',skiprows=1,usecols=(0,2,3,4,5),max_rows=9)
fig,axs=p.subplots(2,1,figsize=(9,6),sharex=True)
x=a[:,0]/1000
for ax in axs:ax.grid(alpha=.22);ax.axvline(15.5,color='#377985',ls=':')
axs[0].fill_between(x,a[:,2:].min(1),a[:,2:].max(1),color='#bfdeea',label='三种流道细分范围')
axs[0].plot(x,a[:,4],'o-',color='#134966',label='2048 条流道')
axs[0].axhline(10,color='#c75433',ls='--',label='10 mg 判漏线')
axs[0].legend();axs[0].set_ylabel('千次累计漏胶量（mg）')
axs[1].plot(x,a[:,1]-30.115538875,'o-',color='#b9542f')
axs[1].set_ylabel('千次新增径向磨损（µm）');axs[1].set_xlabel('压盖总轴向力（kN）')
axs[0].set_title('第二次报警后加力扫描  |  20 MPa · 超出原碟簧目录范围的仿真载荷')
fig.tight_layout();fig.savefig('ForceTest/scan.png',dpi=175)
