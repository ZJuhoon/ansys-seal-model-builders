import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as p,numpy as n
p.rcParams['font.sans-serif']=['Microsoft YaHei']
a=n.loadtxt('Extended/test.csv',delimiter=',',skiprows=1)
fig,ax=p.subplots(figsize=(10,5))
for i,c,label in [(5,'#90acc0','1024 条流道'),(4,'#e09140','512 条流道'),(6,'#105479','2048 条流道')]:
 ax.plot(a[:,0],a[:,i],'o-',color=c,label=label,lw=2)
ax.axhline(10,color='#bb3440',ls='--',label='判漏线 10 mg')
ax.set_ylim(9,16);ax.set_xticks(a[:,0]);ax.set_xticklabels([str(round(x)) for x in a[:,0]])
ax.set_xlabel('压盖总预紧力（N）');ax.set_ylabel('补力后 1000 次累计漏胶量（mg）');ax.grid(axis='y',alpha=.2)
ax.legend(ncol=4,loc='lower center');ax.set_title('第二次报警后的补力复核  |  20 MPa · 起始磨损 30.12 µm',loc='left',pad=16)
fig.tight_layout();fig.savefig('Extended/scan.png',dpi=170)
