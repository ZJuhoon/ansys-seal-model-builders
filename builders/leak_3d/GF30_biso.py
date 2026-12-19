from pathlib import Path
import sys;sys.path.insert(0,str(Path.cwd()))
src=Path('../split32.py').read_text(encoding='utf-8-sig').replace('SHPP,ON','''MP,DENS,1,2.10E-9
MP,DENS,2,7.70E-9
MP,DENS,4,7.85E-9
TB,PLAS,1,1,,BISO
TBDATA,1,10.683,235.12
SHPP,ON''')
src=src.replace('NSUBST,3,180,1','NSUBST,8,300,1').replace('scale=-10200','scale=-11428.64')
sys.argv=['biso.py','GF30/new','32','1']
exec(src)

