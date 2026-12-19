from pathlib import Path
import csv,math
root=Path('./runs/preload_sweep')
def results(case):
    data=[]
    for step in range(3,20):
        folder=root/case
        load=folder/f'loads_ls{step}.csv'
        if not load.exists():break
        with load.open() as stream:
            lines=list(csv.reader(stream))[1:]
        forces={line[0].strip():list(map(float,line[1:])) for line in lines}
        with (folder/f'contact_ls{step}.csv').open() as stream:
            raw=[list(map(float,row)) for row in list(csv.reader(stream))[1:]]
        lips=[]
        for pair in (3,4,5):
            band=[(abs(r[3]-r[5]),max(r[6],0) if r[7]>=2 else 0) for r in raw if r[1]==pair]
            assert abs(sum(d for d,p in band)-5)<.001
            lips.append(sum(d*p for d,p in band)/5)
        f=-forces['PRELOAD'][2]
        err=forces['R10_FOLL'][1]+forces['R11_FOLL'][1]-f
        data.append((f,-forces['GLAND'][0],*lips,err))
    return data

def band(case,step,pair=5):
    raw=[list(map(float,r)) for r in list(csv.reader((root/case/f'contact_ls{step}.csv').open()))[1:]]
    points=sorted((min(r[3],r[5]),abs(r[3]-r[5]),max(0,r[6]) if r[7]>=2 else 0) for r in raw if r[1]==pair)
    scores=[]
    for i in range(len(points)):
        width=0
        score=1e6
        for _,dz,p in points[i:]:
            width+=dz
            score=min(score,p)
            if width>=.49999:
                scores.append(score)
                break
    width=best=0
    for _,dz,p in points:
        width=width+dz if p>=22 else 0
        best=max(best,width)
    return max(scores),best,max(row[2] for row in points)

import numpy as np
curve=np.loadtxt('./input/来源/碟簧联算资料_20261218/碟簧与结构联算资料_20261213/03_碟簧理论曲线.csv',delimiter=',',skiprows=1)
stroke=curve[:,0]
force=curve[:,3]
wearfactor=1.21e-7*.5815338927254253*1000*10800
grid=[]
for h in [0,5,10,15,20,25]:
    case='reband15' if h==15 else 'band'+str(h)
    rows=results(case)
    if len(rows)==4:
        grid.append((h,np.array([list(row[1:5])+list(band(case,j)) for j,row in enumerate(rows,3)])))
loads=np.array([6000,8000,9500,force[-1]])
def state_at(f,h):
    by_depth=np.array([[np.interp(f,loads,col) for col in mat.T] for z,mat in grid])
    return np.array([np.interp(h,[z for z,mat in grid],col) for col in by_depth.T])
def setting(f,h):
    return np.interp(f,force,stroke)+state_at(f,h)[0]
def trace(initial,mode=3):
    lock=setting(initial,0)
    t=0
    events=[]
    for i in range(1+round(grid[-1][0]*10)):
        h=i/10
        f=initial
        for _ in range(7):
            f=np.interp(lock-state_at(f,h)[0],stroke,force)
        data=state_at(f,h)
        if data[4]<22:
            reset=state_at(initial,h)
            events.append([round(v,3) for v in [h,t,f,reset[4],data[4]]])
            if reset[4]<22:break
            lock=setting(initial,h)
            data=reset
        t+=.1/(wearfactor*data[mode])
    return events

def strategy(initial,method=3):
    setting0=setting(initial,0)
    t=0
    history=[]
    for i in range(round(grid[-1][0]*20)+1):
        h=i/20
        f=initial
        for _ in range(6):
            f=np.interp(setting0-state_at(f,h)[0],stroke,force)
        data=state_at(f,h)
        if data[4]<22:
            history.append((h,t*24,f,setting0))
            if len(history)==2 or state_at(loads[-1],h)[4]<22:
                break
            setting0=setting(loads[-1],h)
            data=state_at(loads[-1],h)
        t+=.05/(wearfactor*data[method])
    return history

def limit(index):
    samples=[]
    for h,case in enumerate(['match0','match20','match40','high60','ref80','high100','high120']):
        rows=results(case)
        if len(rows)!=4:break
        samples.append((20*h,rows[index][2]))
    days=0
    for (x,p),(y,q) in zip(samples,samples[1:]):
        if q<=22:
            y=x+(y-x)*(p-22)/(p-q)
            q=22
        days+=(y-x)*math.log(p/q)/(wearfactor*(p-q)) if p!=q else (y-x)/(wearfactor*p)
        if q==22:return samples,round(y,2),round(days,3)
    return samples,None,round(days,3)
def day_target():
    lo,hi=9500,10890
    for _ in range(12):
        mid=(lo+hi)/2
        if strategy(mid)[0][1] < 24:lo=mid
        else:hi=mid
    return hi
from matplotlib import pyplot as plt, font_manager
import matplotlib
matplotlib.use('Agg')
import shutil
out=Path('./out/径向压力优化_20261218')
out.mkdir(exist_ok=True)
font='C:/Windows/Fonts/msyh.ttc'
font_manager.fontManager.addfont(font)
plt.rcParams.update({'font.family':font_manager.FontProperties(fname=font).get_name(),'axes.spines.top':False,'axes.spines.right':False,'font.size':10,'axes.unicode_minus':False})
for n,name in enumerate(['网格','总位移','内唇接触压力']):
    shutil.copyfile(root/'band0'/f'trial00{n}.png',out/f'ANSYS_{name}.png')
cases=[9500,10000,10500,10890]
fig,axes=plt.subplots(1,2,figsize=(12,5.4))
fig.subplots_adjust(left=.078,right=.97,top=.8,bottom=.2,wspace=.27)
fig.text(.055,.91,'三道 V 型填料  |  预紧力与磨损后的径向接触压力',size=16,weight='bold',color='#173852')
ax=axes[0]
for i,color in enumerate(['#005679','#188574','#bd5b17']):
    rows=results('sweep')
    ax.plot([v[0]/1000 for v in rows],[v[i+2] for v in rows],'.-',label='R'+str(i+1),color=color,lw=2,ms=9)
ax.axvspan(0,10.89,color='#e6f2ec')
ax.axvline(10.89,color='#557467',ls='--')
ax.text(10.1,46,'10.89 kN',ha='right',size=9)
ax.set(xlim=(0,35),ylim=(0,56),xlabel='四组轴向总力（kN）',ylabel='内唇整带平均接触压力（MPa）')
ax.legend(frameon=False,ncol=3,loc='upper left')
ax.set_title('新件  /  绿色区为碟簧资料覆盖范围',loc='left',pad=10)
ax=axes[1]
for k,color in enumerate(['#005679','#188574','#bd5b17','#78449e']):
    samples=limit(k)[0]
    ax.plot([x for x,y in samples],[y for x,y in samples],'o-',color=color,label=f'{results("match0")[k][0]/1000:.2f} kN',ms=4)
ax.axhline(22,color='#984040',ls='--')
ax.text(1,20,'22 MPa',color='#984040')
ax.set(xlabel='三道内唇同步单边磨损（µm）',ylabel='R1 整带平均接触压力（MPa）')
ax.set_title('超出碟簧资料范围的恒力试算',loc='left',pad=10)
ax.legend(frameon=False,ncol=2,fontsize=9)
for ax in axes:ax.grid(alpha=.2)
fig.text(.055,.045,'20 MPa 入口面压  /  22 MPa 为比较线  /  独立静力工况，未作实际泄漏率标定',color='#506577')
fig.savefig(out/'四档压力对比.png',dpi=160)
plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(12,5.5))
fig.subplots_adjust(left=.075,right=.97,top=.79,bottom=.19,wspace=.27)
fig.text(.055,.91,'R3 内唇  |  预紧力和磨损对连续接触带的影响',size=16,weight='bold',color='#173852')
for ax,case,title in zip(axes,['band0','band10'],['新件','三道各磨损 10 µm']):
    for step,color in zip([4,5,6],['#7d91a8','#007569','#b75622']):
        raw=[list(map(float,r)) for r in list(csv.reader((root/case/f'contact_ls{step}.csv').open()))[1:]]
        points=sorted(((r[3]+r[5])/2,r[6]) for r in raw if r[1]==5)
        ax.plot(*zip(*points),'.-',color=color,label=f'{loads[step-3]/1000:.2f} kN',ms=6)
    ax.axhline(22,color='#973434',ls='--')
    ax.set(xlabel='原始轴向坐标 z（mm）',ylabel='单元接触压力（MPa）',ylim=(0,42))
    ax.grid(alpha=.2)
    ax.set_title(title,loc='left')
    ax.legend(frameon=False,loc='upper left')
fig.text(.055,.045,'20 MPa 入口面压  /  虚线为 22 MPa 经验比较线  /  横轴为 R3 内唇接触单元中点',color='#506577')
fig.savefig(out/'R3接触带.png',dpi=160)
plt.close(fig)
lines=["# 三道 V 型填料径向压力与碟簧调节比较","",
"2026-12-18 · MAPDL 2025 R2 · 20 MPa 入口面压 · 每天 10,800 模","",
"## 设计判断","",
"在已提供的 Mubea 180006 理论曲线内，三道内唇整带平均压力同时达到 25–40 MPa 的方案为零。四组总力 10.89 kN 对应单组压缩约 2.10 mm，仅作曲线参考端点。整机许可载荷、换装净行程和实装预紧仍缺。若按 R3 局部连续带评分，约 26 MPa 可作为试验候选。该值对应局部压力指标，涉及的操作时间取决于带宽与磨损系数。现有结果无法支持一周只调一次的目标。","",
"## 三道整带平均压力目标","",
"按每道轴侧内唇初始圆柱面积加权，开口区计零。三道的最小值由 R1 控制。对四组试算恒力分别建立独立磨损截面，将 R1 均压降到 22 MPa 作为比较点，以分段线性压力曲线积分 dh/(kₛ p s)。实际碟簧曲线不覆盖这些总力，表中时间仅用于比较。","",
"| 目标 MPa | 总力 kN | R1 / R2 / R3 初始均压 MPa | R1 初始磨损 µm/天 | 比较点 µm | 约天数 |",
"|---:|---:|---:|---:|---:|---:|"]
for i,row in enumerate(results("match0")):
    samples,h,t=limit(i)
    lines.append(f"| {25+i*5} | {row[0]/1000:.2f} | {row[2]:.2f} / {row[3]:.2f} / {row[4]:.2f} | {row[2]*wearfactor:.2f} | {h:.1f} | {t:.2f} |")
lines+=["","载荷仅为试算点。加密接触边后的 check 组在相同量级总力下，R1 分别为 24.66、29.59、34.55、39.52 MPa。按 25–40 MPa 目标取整，偏差约 0.34–0.48 MPa。高载荷可能超出线弹性材料适用范围。","",
"## 在碟簧理论曲线内比较 R3 轴侧连续接触带","",
"沿每个闭合内唇连续区间，取长度至少 0.50 mm 的窗口，先求各窗口内最低单元比压，再取这些最低值中的最大值。该数表示有多大压力能连续维持 0.50 mm。带宽为本次假设，细网格上约需 3 个相邻单元。在四档基础力下，R3 提供的该项压力最高。降到 22 MPa 时记一次调节需求。并未用出口实际漏率验证这一触发线。","",
"| 初始力 kN | 每组压缩 mm | R3 均压 MPa | 带内保证压力 MPa | R3 初始均磨损 µm/天 | 首调磨损 µm | 首调 h | 补至参考端点后再触发的累计 h |",
"|---:|---:|---:|---:|---:|---:|---:|---:|"]
for f in (9500,10000,10200,10500,10890):
    v=state_at(f,0)
    a,b=strategy(f)
    lines.append(f"| {f/1000:.2f} | {np.interp(f,force,stroke):.3f} | {v[3]:.2f} | {v[4]:.2f} | {v[3]*wearfactor:.2f} | {a[0]:.1f} | {a[1]:.1f} | {b[1]:.1f} |")
lines+=["","把一次无需人工调节的时间先设为 24 h，在满足这个约束的方案中选择初始磨损最低者。插值边界约 %.2f kN，取约 10.2 kN 为试验候选，四组均载时每组 2.55 kN。首次触发时约 10.06 kN。补至曲线端点需增加约 0.83 kN，对应理论锁紧位置变化约 0.19 mm。到下一次触发时只剩很小的加力余地。这个策略只做一次补紧。"% (day_target()/1000),"",
"假设弹簧回弹时沿同一理论加载曲线，忽略迟滞。锁紧后每组碟簧压缩量与压盖下移量之和保持固定，随磨损迭代平衡。每 0.05 µm 更新一次，按 R3 整带平均压力推进三道等量磨损。若改用 0.5 mm 窗口压力估算局部磨损，10.2 kN 的首调时间缩至约 18.5 h。若将带宽改为 0.75 mm，9.5 和 10.89 kN 档首次触发约 5 和 20 h。受这两项假设影响，24 h 间隔尚无保证。","",
"## 求解与核对","",
"由历史 p230.inp 的三道轴对称模型派生，R1–R3 各保留两侧楔面，轴径 22 mm，初始单边过盈 20 µm。填料线弹性 E=700 MPa，ν=0.42，摩擦系数 0.18。以位移临时就位，释放轴向约束并加压盖力，再施加入口 20 MPa 面压，随后扫描总力。未启用流体压力渗透。计算采用独立静态磨损轮廓，三道内径同时扩大，沿原锥面回切。未模拟真实不均匀磨损、蠕变、热效应和三维动态流路。","",
"每模按 200 rpm 进料 1 s、100 mm 轴向注射、同步旋转回退 100 mm 计算，总滑移 0.581534 m。比磨损系数暂取 1.21×10⁻⁷ mm³/(N·m)，原单位与本机配副未标定。按每天 10,800 模，初始磨损约为 0.75995 × 内唇均压（µm/天）。","",
"band0、band5、band10、reband15、band20、band25 为工作范围主表，按各 0、5、10、15、20、25 µm 和 6、8、9.5、10.89 kN 做插值。新件 10.89 kN 的 R3 整带均压在 sweep、band0、check 三种载荷过程或网格下为 20.39、20.45、20.57 MPa。带宽 0.50 mm 下相应压力约 27.30、27.39、27.56 MPa。","",
"verify14 独立核对点在装配步出现一次畸变，二分后完成，14 µm 与 10.07 kN 时带内压力 22.04 MPa，插值预测 22.02 MPa。此点仅作辅助对照。80 µm 主表改用加密就位子步的 ref80。其余中断或有畸变的目录仅保留诊断。主表按独立工况计算，结果用于试验筛选。","",
"## 逐档可追溯数据","",
"| 目录 | 加载步 | 轴向总力 N | 压盖下移 mm | R1 MPa | R2 MPa | R3 MPa | R3 最长连续 ≥22 MPa 带宽 mm | 压盖传力差 N |",
"|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
for case in ['band0','band5','band10','reband15','band20','band25','sweep','check','match0','match20','match40','high60','ref80','high100','high120']:
    log=(root/case/'trial.out').read_text(errors='ignore')
    assert 'RUN COMPLETED' in log and 'NUMBER OF ERROR   MESSAGES ENCOUNTERED=          0' in log,case
    for step,row in enumerate(results(case),3):
        lines.append(f"| {case} | {step} | {row[0]:.1f} | {row[1]:.4f} | {row[2]:.2f} | {row[3]:.2f} | {row[4]:.2f} | {band(case,step)[1]:.3f} | {row[5]:.2f} |")
(out/'分析说明.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines[:26]))