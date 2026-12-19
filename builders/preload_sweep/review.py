from pathlib import Path
import subprocess as s,os,shutil
for src,folder,steps in [('band0','review0',[(5,9500),(6,10890)]),('verify14','review14',[(6,10070)])]:
 w=Path(folder);w.mkdir(exist_ok=True)
 for ext in ['db','rst']:shutil.copy2(Path(src)/('trial.'+ext),w)
 a='/FILNAME,trial\nRESUME,trial,db\n/POST1\nFILE,trial,rst\n/SHOW,PNG\n/GFILE,1700\n/GRAPHICS,FULL\n/VIEW,1,0,0,1\n/TRIAD,OFF\n/FOCUS,1,11,-5.9,0\n/DIST,1,3.1\n'
 for st,force in steps:
  a+=f"""ALLSEL
SET,{st},LAST
ESEL,S,TYPE,,3
ESEL,R,REAL,,5
ETABLE,ERAS
ETABLE,CPRES,CONT,PRES
/TITLE,R3 - contact MPa - {force} N - wear {0 if src=='band0' else 14} um
PLETAB,CPRES,NOAV
/OUTPUT,table{st},txt
PRETAB,CPRES
/OUTPUT
"""
 (w/'review.inp').write_text(a+'/SHOW,CLOSE\nFINISH\n/EXIT,NOSAVE')
 print(s.call([os.environ['AWP_ROOT252']+'/ansys/bin/winx64/ANSYS252.exe','-b','-smp','-np','2','-j','review','-dir',str(w.resolve()),'-i','review.inp','-o','review.out'],cwd=w,creationflags=s.CREATE_NO_WINDOW))
