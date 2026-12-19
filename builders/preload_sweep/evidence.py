# coding: utf-8
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import shutil,zipfile
src=Path('analysis.py').read_text(encoding='utf8').split('from matplotlib import pyplot')[0]
src=src.replace("root=Path('./runs/preload_sweep')","root=Path('.')").replace(next(l for l in src.splitlines() if l.startswith('curve=')),"curve=np.loadtxt('180006.csv',delimiter=',',skiprows=1)")
exec(src)
D=Path('./out/径向压力优化_20261218/26MPa_预紧力核对');D.mkdir(exist_ok=True)
two=Path('./out/径向压力优化_20261218/10200N_直接复算');three=Path('./out/三维实体复算_10200N_20261218')
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':11,'pdf.fonttype':42,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'text.color':'#16334a'})
pdf=PdfPages(D/'26.26MPa_选值与三维核对.pdf')
def page(t,s):
 f=plt.figure(figsize=(13,7.6))
 f.text(.055,.91,t,fontsize=21,weight='bold')
 f.text(.055,.846,s,fontsize=12)
 return f
def save(f,n,foot):
 f.text(.055,.045,foot,color='#44596e',size=10)
 if n:f.savefig(D/(n+'.png'),dpi=165)
 pdf.savefig(f);plt.close(f)
model="""rows=[]
for F in [9500,10000,10200,10500,10890]:
 d=state_at(F,0);a,b=strategy(F)
 rows.append([F,d[4],d[3],d[3]*wearfactor,a[0],a[1],a[2],b[1],strategy(F,4)[0][1]])
with open(D/'筛选复算.csv','w',encoding='utf-8-sig',newline='') as f:
 t=csv.writer(f);t.writerow('预紧N,初始带压MPa,R3均压MPa,初始磨损um每天,首调磨损um,首调h,首调剩余N,补一次再触发累计h,带压磨损法首调h'.split(','));t.writerows(rows)
print(rows,day_target(),band('verify14',6))
"""
exec(model)
(D/'replay.py').write_text("# coding: utf-8\n"+src+"\nD=Path('.')\n"+model,encoding='utf8')
f=page('为什么当时选了 26.26 MPa？','二维条件筛选    /    五档候选中，先满足首调间隔至少 24 小时，再比较初始日磨损。')
a=f.add_axes([.077,.22,.405,.52]);b=f.add_axes([.57,.22,.39,.52])
x=np.arange(5);v=np.array(rows)
for ax,idx,yl,lim in [(a,5,'预计首次调节间隔（小时）',(0,34)),(b,3,'预计初始磨损速度（μm/天）',(13.5,16))]:
 ax.set(ylim=lim,xticks=x,ylabel=yl,xlabel='R3 初始局部带压（MPa）')
 ax.set_xticklabels(['%.2f'%i for i in v[:,1]])
 ax.grid(axis='y',alpha=.2)
 for i,r in enumerate(rows):
  c='#007a69' if i==2 else '#7893aa'
  if idx==5:ax.bar(i,r[idx],color=c,width=.6)
  else:ax.scatter(i,r[idx],color=c,s=98,zorder=4)
  ax.text(i,r[idx]+(.8 if idx==5 else .1),'%.2f'%r[idx],ha='center',weight='bold',color='#193750')
a.axhline(24,ls='--',color='#af3b45');b.plot(x,v[:,3],lw=1.6,color='#89a9bf')
save(f,'01_候选压力筛选','按每天 10,800 模、三道等磨损、22 MPa 触发线估算。绿色为选中档。若用局部带压推算磨损，首调间隔缩为 18.50 小时。')
f=page('10,200 N 是怎样得到的？','左图取自原二维预紧扫描，右图取自 180006 碟簧理论曲线。橙色叉号为独立加载复算。')
a=f.add_axes([.08,.225,.39,.51]);b=f.add_axes([.57,.225,.39,.51])
a.plot(loads[2:]/1000,grid[0][1][2:,4],'o-',lw=2,color='#156481')
a.scatter(10.2,v[2,1],s=85,color='#007a69',zorder=5)
a.scatter(10.2,26.29533,marker='x',color='#c8551b',s=105,zorder=6,lw=2)
a.axvline(10.2,ls=':',color='grey')
a.set(xlim=(9.35,11.08),ylim=(24.7,27.9),xlabel='总预紧力（kN）',ylabel='二维 R3 局部带压（MPa）')
for x,y,t in [(9.5,25.11329,'9.50 kN / 25.11'),(10.2,26.26,'10.20 kN / 26.26'),(10.89,27.39,'10.89 kN / 27.39')]:a.text(x-.1 if x<10 else x-.55,y+.19,t)
b.plot(stroke,force/1000,color='#156481',lw=2);b.scatter([1.94974],[10.2],color='#007a69',s=85,zorder=3)
b.plot([0,1.94974,1.94974],[10.2,10.2,0],'--',color='#007a69');b.set(xlim=(0,2.2),ylim=(0,12),xlabel='每组压缩量（mm）',ylabel='四组总预紧力（kN）')
b.text(.13,10.65,'1.9497 mm / 10.20 kN')
for ax in (a,b):ax.grid(alpha=.18)
save(f,'02_带压反查预紧力','原插值反算约 10,199 N，按 10,200 N 直接复算得 26.295 MPa。四组均载时每组 2,550 N，装配可用行程和载荷仍待核实。')
for title,sub,images,foot in [
('三维验证    /    预紧力相同，压力沿圆周变化','原接触带位置    /    10,200 N    /    20 MPa 介质    /    32 个扇区',[three/'同位置压力对比.png'],'20 μm 过盈且带切口时，带压最低 9.45 MPa、最高 29.18 MPa，均值 23.97 MPa。名义尺寸下均值 18.59 MPa。'),
('原始工程图    /    插值两端','二维新件，R3 内唇单元压力。左为 9,500 N，右为 10,890 N。',['review0/trial000.png','review0/trial001.png'],'band0 / LS5、LS6。图例显示单元压力范围，带压按至少 0.50 mm 的连续段取最小值，再在各段中选最大值。'),
('原始工程图    /    接近调节参考线','三道内唇单边各磨损 14 μm    /    10,070 N    /    介质压力 20 MPa',['review14/trial000.png'],'verify14 / LS6。连续三单元压力为 22.041、23.897、29.240 MPa。此结果用于检查插值，未测量实际泄漏。'),
('原始工程图    /    10,200 N 二维直接求解','新件    /    LS5    /    左为总位移（mm），右为内唇接触压力（MPa）',[two/'04_ANSYS_总位移.png',two/'05_ANSYS_内唇接触压力.png'],'压盖名义力 10,200 N，面压积分 10,200.44 N，随动件反力 10,203.23 N。R3 均压 19.48 MPa，局部带压 26.30 MPa。'),
('原始工程图    /    10,200 N 三维实体复核','20 μm 单边过盈，保留切口    /    左为装配网格，右为内孔接触压力（MPa）',[three/'split32/装配网格.png',three/'split32/接触压力剖切.png'],'split32 / LS3。由 STEP 密封区重建全圆周子模型，碟簧等效加载。周向仅 8/32 个扇区达到二维直接求解参考值。'),
('原始工程图    /    名义内径三维对照','图纸名义尺寸，保留切口    /    左为总位移（mm），右为内孔接触压力（MPa）',[three/'nominal32/剖切位移.png',three/'nominal32/接触压力剖切.png'],'nominal32 / LS3。R3 整道均压 17.04 MPa，单元峰压 24.41 MPa，原接触带没有扇区达到 26.26 MPa。')]:
 f=page(title,sub)
 for i,p in enumerate(images):
  a=f.add_axes([.04+i*.46,.108,.45 if len(images)>1 else .92,.68])
  a.imshow(plt.imread(p));a.axis('off')
 save(f,None,foot)
pdf.close()
with zipfile.ZipFile(D/'二维筛选复算包.zip','w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 z.write('180006.csv')
 for name in ['band0','band5','band10','reband15','band20','band25','verify14','review0','review14']:
  for p in Path(name).iterdir():
   if p.suffix in ['.inp','.out','.txt','.csv','.png','.db','.rst']:z.write(p)
 for p in D.iterdir():
  if p.suffix in ['.csv','.pdf','.png','.py']:z.write(p,p.name)
 z.write('review.py')
with zipfile.ZipFile(D/'二维筛选复算包.zip') as z:print(z.testzip(),len(z.namelist()))

