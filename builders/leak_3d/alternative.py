from pathlib import Path
import numpy as np,math,sys,csv
from phase_flow import Film,PHASES,RADIUS,CIRCUMFERENCE
import flow
def film_flow(film, gaps, dx, phase, pressure=20e6, transport=1.):
    """p>=0 relative to air; liquid fraction <=1; unique constant liquid flux."""
    axial = phase.speed_axial
    speed = math.hypot(axial, RADIUS*phase.omega)
    eta, tangent = film.viscosity(speed/gaps)
    axial_fraction = (axial/speed)**2 if speed else 0
    inv_mu = (1-axial_fraction)/eta + axial_fraction/tangent
    resist = 12*dx/(CIRCUMFERENCE*gaps**3*inv_mu)
    drag = 0.5*CIRCUMFERENCE*gaps*axial*transport
    if axial == 0 or transport == 0:
        return pressure/sum(resist), 1., 0., pressure
    if axial > 0:
        def profile(q):
            p, min_fraction, peak = 0., 1., 0.
            for r, d in zip(resist[::-1], drag[::-1]):
                prev = p+r*(q-d)
                if prev < 0:
                    min_fraction = min(min_fraction, (q+p/r)/d)
                    p = 0.
                else:
                    p = prev
                peak = max(peak,p)
            return p, min_fraction, peak
        target = pressure
    else:
        def profile(q):
            p, min_fraction, peak = pressure, 1., pressure
            for r, d in zip(resist, -drag):
                nxt = p-r*(q+d)
                if nxt < 0:
                    frac = (p/r-q)/d
                    if frac < 0:
                        return -1., 0., peak
                    min_fraction = min(min_fraction, frac)
                    p = 0.
                else:
                    p = nxt
                peak = max(peak,p)
            return -p, min_fraction, peak
        target = 0.
        if profile(1e-32)[0] < 0:
            return 0., 0., 0., pressure
    lo, hi = 0., pressure/sum(resist)+max(abs(drag))
    for _ in range(64):
        mid = (lo+hi)*.5
        if profile(mid)[0] >= target:
            hi = mid
        else:
            lo = mid
    q = (lo+hi)*.5
    achieved, fraction, peak = profile(q)
    return q, fraction, achieved-target, peak


def evaluate(film, gaps, dx, phase, cap):
    """Solve for the largest entrainment multiplier within the chosen peak-pressure scenario."""
    if cap == 0:
        return 0., film_flow(film,gaps,dx,phase,transport=0.)
    raw = film_flow(film,gaps,dx,phase)
    if phase.speed_axial <= 0 or raw[3] <= cap:
        return 1., raw
    lower, upper = 0.,1.
    for _ in range(23):
        probe = (lower+upper)*.5
        if film_flow(film,gaps,dx,phase,transport=probe)[3] > cap:
            upper = probe
        else:
            lower = probe
    return lower, film_flow(film,gaps,dx,phase,transport=lower)

def axial(c):
 def read(s):return np.loadtxt(c+'/'+s+'.csv',delimiter=',')
 F=read('faces').astype(int);N=read('nodes');G=read('gaps');P=read('press')
 sel=np.isin(F[:,1],[3,4,5])
 assert np.all(F[:,0]==G[:,0]) and np.all(F[:,0]==P[:,0])
 gaps=np.where(G[sel,2]<0,-G[sel,2],0.).reshape(48,32)*.001
 dx=np.ptp(N[F[sel,4:]-1,3],axis=1).reshape(48,32)*.001
 lanes=np.where(gaps.min(axis=0)>0)[0]
 result=np.zeros(4)
 film=Film('4370')
 for k in lanes:
  for j,p in enumerate(PHASES+(PHASES[0]._replace(omega=0.),)):
   q=evaluate(film,gaps[:,k],dx[:,k],p,20e6)[1][0]
   result[j]+=q*[1,1,1,5][j]*1140*1e9/32
 return len(lanes),result
s=.1+math.pi*.022*200/60+math.hypot(.1,math.pi*.022*200/60)
print('travel',s)
cycles=0
with open('gap_only.csv','w',newline='',encoding='utf-8-sig') as o:
 w=csv.writer(o)
 w.writerow(['磨损um','R1平均MPa','R2平均MPa','R3平均MPa','磨损um每千次','等效累计次数','切口mg每千次','轴面直通列数','旋转mg','注射mg','回退mg','静止mg','两路合计mg每千次'])
 for h,c in [(0,'../split32'),(14,'h14'),(20,'../nominal32'),(40,'h40'),(80,'h80')]:
  if not Path(c,'slit3.csv').exists():continue
  dose,ps=flow.run(c,12)
  n,q=axial(c)
  rate=np.mean(ps)*s*1.21e-7*1e3
  if h:cycles+=(h-last)*math.log(rate/prev)/(rate-prev)
  last,prev=h,rate
  row=[h,*ps,rate*1000,round(cycles),dose,n,*q,dose+sum(q)]
  w.writerow(row);print(row)

