import re,math
src=open('core.step',errors='ignore').read()
entities=dict(re.findall(r'#(\d+)\s*=\s*([^;]+);',src))
def sub(n):return re.findall(r'#(\d+)',entities[n])
profiles={}
for k,v in entities.items():
 if not v.startswith('MANIFOLD_SOLID_BREP'): continue
 seen=set();q=[k];points=set()
 while q:
  n=q.pop()
  if n in seen:continue
  seen.add(n)
  if entities[n].startswith('VERTEX_POINT'):
   x,y,z=map(float,entities[sub(n)[0]].split('(')[-1].split(')')[0].split(','))
   points.add((round(math.hypot(x,y),5),round(z,5)))
  else:q.extend(sub(n))
 profiles[int(k)]=sorted(points)

