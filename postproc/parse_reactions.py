# -*- coding: utf-8 -*-
import re, os, json, io
POST = r".\\post1"
GROUPS = {"preload":"grp_preload.txt","fixed":"grp_fixed.txt","shaft":"grp_shaft.txt","weakspring":"grp_weakspring.txt"}
tok = re.compile(r"[-+]?\d+\.\d+E[-+]\d+")
node_re = re.compile(r"^\s*(\d+)")
def parse(path):
    sx=sy=sz=0.0; rows=0; maxz=0.0; nz=0
    with io.open(path,"r",errors="ignore") as f:
        for line in f:
            m=node_re.match(line)
            if not m: continue
            vals=tok.findall(line)
            if not vals: continue
            rows+=1
            if len(vals)>=3:
                fx,fy,fz=float(vals[0]),float(vals[1]),float(vals[2])
                sx+=fx; sy+=fy; sz+=fz
            elif len(vals)==1:
                fz=float(vals[0]); sz+=fz
            if abs(fz)>abs(maxz): maxz=fz
            if abs(fz)>1e-12: nz+=1
    return {"rows":rows,"sum_FX":sx,"sum_FY":sy,"sum_FZ":sz,"sum_total":(sx*sx+sy*sy+sz*sz)**0.5,"max_abs_FZ":maxz,"nonzero_FZ":nz}
out={}
for g,fn in GROUPS.items():
    out[g]=parse(os.path.join(POST,fn))
eqz=sum(out[g]["sum_FZ"] for g in out)
out["axial_Z_equilibrium_sum"]=eqz
with io.open(os.path.join(POST,"reaction_summary.json"),"w",encoding="utf-8") as f:
    json.dump(out,f,indent=2,ensure_ascii=False)
for g,r in out.items():
    if g=="axial_Z_equilibrium_sum": continue
    print("%-12s rows=%6d FX=%+.5e FY=%+.5e FZ=%+.5e |F|=%.5e max|FZ|=%.5e nz=%d"%(g,r["rows"],r["sum_FX"],r["sum_FY"],r["sum_FZ"],r["sum_total"],r["max_abs_FZ"],r["nonzero_FZ"]))
print("Z equilibrium residual = %+.5e N"%eqz)
