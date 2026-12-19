from pathlib import Path
import subprocess,sys,os,shutil
w=Path('ForceTest/h'+sys.argv[1])
assert 'FINAL_TIME=27' in (w/'solve.out').read_text(errors='ignore').replace(' ','')
plot=Path('plot.inp').read_text().split('/SHOW,PNG')[0].split('SET,3,LAST')[1]
pressure=(w/'model.inp').read_text().split('ETABLE,CPR')[1].split('/OUTPUT,reactions')[0]
lines=['/FILNAME,seal','RESUME,seal,db','/POST1','FILE,seal,rst']
for step in range(18,28):
 d=w/str(step);d.mkdir(exist_ok=True)
 for f in ['faces.csv','nodes.csv','model.inp']:shutil.copy(w/f,d/f)
 lines+=['SET,%d,LAST'%step,plot.replace('*CFOPEN,','*CFOPEN,%d/'%step),'ETABLE,ERAS','ESEL,S,TYPE,,3','ETABLE,CPR'+pressure.replace('*CFOPEN,','*CFOPEN,%d/'%step),'/OUTPUT,%d/rf,txt'%step,'PRRSOL,F','/OUTPUT','ETABLE,ERAS']
lines+=['FINISH','/EXIT,NOSAVE']
(w/'all.inp').write_text('\n'.join(lines))
subprocess.run([os.environ['AWP_ROOT252']+'/ansys/bin/winx64/ANSYS252.exe','-b','-smp','-np','2','-j','extract','-dir',str(w.resolve()),'-i','all.inp','-o','extract.out'],cwd=w,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
subprocess.run([sys.executable,'audit.py']+[str(w/str(i)) for i in range(18,28)],check=True)



