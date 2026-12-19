import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as p, numpy as np
p.rcParams['font.sans-serif']=['Microsoft YaHei']
x=np.loadtxt('R326/life.csv',delimiter=',',skiprows=1)
x=x[x[:,0]<=29818]
fig,ax=p.subplots(2,1,figsize=(9,6),sharex=True)
for a in ax:a.grid(alpha=.2)
ax[0].plot(np.r_[0,x[:,0]],np.r_[26.26,x[:,3]],label='随磨损卸载',color='#134d70')
ax[0].plot(np.r_[0,x[:,0]],np.r_[29.85,x[:,4]],label='14,044 N 目录压平力对照',color='#0c8977')
ax[0].axhline(26.26,color='#b74636',ls='--',label='恢复目标 26.26 MPa')
ax[0].legend(ncol=3,fontsize=9);ax[0].set_ylim(16,33);ax[0].set_ylabel('R3 连续带压力 (MPa)')
ax[1].plot(x[:,0],x[:,-1],color='#134d70')
ax[1].axhline(10,color='#b74636',ls='--');ax[1].set_ylabel('最近千次累计漏胶 (mg)');ax[1].set_xlabel('累计工作循环');ax[1].text(11500,8,'首漏约 29,800 次 · 磨损约 30.1 µm')
fig.tight_layout();fig.savefig('R326/result.png',dpi=170)
