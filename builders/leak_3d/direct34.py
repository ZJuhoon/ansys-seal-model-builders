import sys
from pathlib import Path
h=float(sys.argv[1])
s=Path('h30.py').read_text(encoding='utf-8-sig').replace('11.010','%.7f'%(10.98+h/1000))
s=s.replace("out('TIME,3",'''out("TIME,3","")
out("NSUBST,2,150,1")
out("SOLVE")
for j,force in enumerate([12000,14000,16000,17000,18000,19000,20000,22000]):
 for n,v in pre.items():out('F',n,'FZ',round(v[2]*scale*force/10200,9))
 out('TIME',4+j)
 out('NSUBST,1,100,1')
 out('SOLVE')
out('FINISH\\nSAVE')
#out('TIME,3''')
sys.argv=['h30.py','Direct3/h'+sys.argv[1],'32','1']
exec(s)

