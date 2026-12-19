from pathlib import Path
exec(Path('analysis.py').read_text(encoding='utf8').split('from matplotlib import pyplot')[0])
for case in ['match0','match20','match40','high60','ref80','high100','high120']:
 print(case,[(round(r[0]), round(r[4],2),round(band(case,j)[0],2)) for j,r in enumerate(results(case),3)])
for idx in range(4):
 v=[results(c)[idx][4] for c in ['match0','match20','match40','high60','ref80','high100','high120']]
 print(sum(20*math.log(p/q)/(p-q)/wearfactor*24 for p,q in zip(v,v[1:])))
