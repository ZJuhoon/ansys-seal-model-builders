from pathlib import Path
import os,sys,subprocess,shutil
h=sys.argv[1];a=Path('Extended/h'+h);w=Path('Restore/h'+h);w.mkdir(parents=True)
for p in a.iterdir():
 if p.is_file() and (p.suffix in ['.r002','.r001','.rdb','.rst','.ldhi','.esav','.db'] or p.name in ['model.inp','nodes.csv','faces.csv']):shutil.copy(p,w)
forces=[14500,15000,15500,16000,17000,18000,19000,20000,22000,24000,26000,28000,30000,32000]
s=['/SOLU','ANTYPE,STATIC,REST,17,1,CONTINUE','ALLSEL']
fs=(a/'model.inp').read_text().split('TIME,9\n')[1].split('TIME,10')[0].splitlines()
for j,F in enumerate(forces):
 for l in fs:
  if l.startswith('F,'):s.append(l.rsplit(',',1)[0]+','+str(float(l.split(',')[-1])*F/10890.44))
 s+=['TIME,'+str(18+j),'NSUBST,1,80,1','SOLVE']
s+=['FINISH','SAVE','/POST1','SET,LAST','*GET,TM,ACTIVE,0,SET,TIME','/COM,FINAL_TIME=%TM%','FINISH','/EXIT,NOSAVE']
(w/'more.inp').write_text('\n'.join(s))
print(subprocess.call([os.environ['AWP_ROOT252']+'/ansys/bin/winx64/ANSYS252.exe','-b','-smp','-np','4','-j','seal','-dir',str(w.resolve()),'-i','more.inp','-o','solve.out'],cwd=w,creationflags=subprocess.CREATE_NO_WINDOW))


