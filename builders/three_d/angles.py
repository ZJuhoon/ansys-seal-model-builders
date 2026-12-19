from geometry import *
for k in [5374,51600,27442]:
 print(k);print([entities[sub(n)[0]] for n in []])
 q=[str(k)]
 for l in range(4):
  q=[i for i in entities if any(s in sub(i) for s in q)]
  print([(i,entities[i][:124]) for i in q[:6]])
 seen=set();q=[str(k)]
 while q:
  n=q.pop()
  if n in seen:continue
  seen.add(n)
  if entities[n].startswith('VERTEX_POINT'):print(entities[sub(n)[0]].split('(')[-1][:55]);break
  q+=sub(n)
