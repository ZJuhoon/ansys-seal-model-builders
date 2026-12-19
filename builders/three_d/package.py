# coding: utf-8
import zipfile,sys,shutil,hashlib
from pathlib import Path
D=Path('./out/三维实体复算_10200N_20261218')
cases=sys.argv[1:]
names=['整环位移','剖切位移','等效应力','填料网格','装配网格','接触压力剖切','内唇接触压力']
for case in cases:
 w=Path(case)
 out=D/case
 out.mkdir(exist_ok=True)
 for i,name in enumerate(names):
  shutil.copy2(w/f'seal00{i}.png',out/(name+'.png'))
 shutil.copy2(w/'lip.csv',out/'内唇单元数据.csv')
with zipfile.ZipFile(D/'3D_MAPDL.zip','w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p in ['core.step','compare.py','geometry.py','audit.py','sector.py','report.py','plot.inp','post.py']:
  z.write(p)
 for case in cases:
  z.write(case+'.py')
  for p in Path(case).iterdir():
   if p.suffix in ['.csv','.out','.inp','.db','.rst','.mntr','.err','.txt'] or (p.name.startswith('seal00') and p.suffix=='.png'):z.write(p)
 for p in D.iterdir():
  if p.suffix in ['.md','.csv','.pdf','.png','.txt'] and not p.name.startswith('test3d'):z.write(p,p.name)
with zipfile.ZipFile(D/'3D_MAPDL.zip') as z:
 print(z.testzip(),len(z.namelist()))



