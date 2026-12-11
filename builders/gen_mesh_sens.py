# -*- coding: ascii -*-
# Mesh sensitivity for high-load diagnostic case D120 (-0.120 mm), axisymmetric two-body.
# Baseline esize=0.25 already solved in sweep_v2; here add coarse 0.35 and fine 0.18.
# Diagnostic only; NOT formal F0.
import os, re, json

SRC = r".\runs\verify\sweep_v2"
OUT = r".\runs\verify\mesh_sens"
os.makedirs(OUT, exist_ok=True)

GEOM_HEAD = """/prep7
et,1,183
keyopt,1,3,1
mp,ex,1,215000$mp,prxy,1,0.30$mp,dens,1,7.85e-9
mp,ex,2,420$mp,prxy,2,0.40$mp,dens,2,2.17e-9
mp,mu,1,0.08
"""
RING = """
k,101,11.00,-8.45
k,102,11.00,-5.95
k,103,11.00,-3.45
k,104,11.62,-2.95
k,105,12.25,-2.45
k,106,12.87,-1.95
k,107,13.50,-1.45
k,108,14.13,-1.95
k,109,14.75,-2.45
k,110,15.38,-2.95
k,111,16.00,-3.45
k,112,16.00,-5.95
k,113,16.00,-8.45
k,114,14.75,-7.45
k,115,13.50,-6.45
k,116,12.25,-7.45
l,101,102$l,102,103$l,103,104$l,104,105$l,105,106$l,106,107
l,107,108$l,108,109$l,109,110$l,110,111$l,111,112$l,112,113
l,113,114$l,114,115$l,115,116$l,116,101
lsel,s,line,,1,16$al,all
"""
GLAND = """
k,501,11.20,-3.133
k,502,13.50,-1.400
k,503,15.80,-3.133
k,504,15.80,0.000
k,505,11.20,0.000
l,501,502$l,502,503$l,503,504$l,504,505$l,505,501
lsel,s,line,,17,21$al,all
allsel,all
"""
DISP = -0.1200

def build(tag, esize):
    o = ["/batch", "/config,noeldb,1",
         "/title,mesh sens %s esize=%.3f disp=%.3f" % (tag, esize, DISP),
         GEOM_HEAD, RING, GLAND,
         "esize,%.4f" % esize,
         "asel,s,area,,1$mat,2$amesh,1",
         "asel,s,area,,2$mat,1$amesh,2",
         "allsel,all",
         "et,2,172$et,3,169",
         "r,1,1.000",
         "lsel,s,line,,3,10$nsll,s,1",
         "type,2$real,1$esurf",
         "allsel,all",
         "lsel,s,line,,17,18$nsll,s,1",
         "type,3$real,1$esurf",
         "allsel,all",
         "lsel,s,line,,13,16$nsll,s,1$cm,N_rear,node$d,all,uy,0",
         "allsel,all",
         "lsel,s,line,,1,2$nsll,s,1$d,all,ux,0",
         "allsel,all",
         "lsel,s,line,,20$nsll,s,1$cm,N_glnd,node$d,all,uy,%.4f" % DISP,
         "allsel,all",
         "/solu", "antype,static", "nlgeom,on",
         "nsubst,20,60,5", "nropt,full", "outres,all,all",
         "solve", "finish",
         "/post1", "set,last",
         "cmsel,s,N_glnd,node", "prrsol", "allsel,all",
         "cmsel,s,N_rear,node", "prrsol", "allsel,all",
         "esel,s,mat,,2",
         "etable,seqv,S,EQV", "etable,xc,CENTRO,X", "etable,yc,CENTRO,Y",
         "esel,s,type,,2",
         "etable,prs,CONT,PRES", "etable,st,CONT,STAT",
         "elist,all,all", "allsel,all", "nlist,all", "ssum",
         "pretab,prs,st", "finish"]
    return "\n".join(o) + "\n"

def precheck(tag, text):
    reasons = []
    lines = text.splitlines()
    gland = [ln for ln in lines if "cm,N_glnd,node" in ln]
    if len(gland) != 1: reasons.append("gland line=%d" % len(gland))
    bc = None
    if gland:
        sub = [s for s in gland[0].split("$") if s.strip().startswith("d,all,uy")]
        if len(sub) != 1: reasons.append("gland bc sub=%d" % len(sub))
        else:
            m = re.match(r"d,all,uy,(-?[0-9.]+)", sub[0].strip())
            bc = float(m.group(1)) if m else None
            if bc is None or abs(bc - DISP) > 1e-4: reasons.append("bc=%s" % bc)
    rear = [ln for ln in lines if "cm,N_rear,node" in ln and "d,all,uy,0" in ln]
    if len(rear) != 1: reasons.append("rear line=%d" % len(rear))
    if len([ln for ln in lines if "d,all,ux,0" in ln]) != 1: reasons.append("ux line")
    if len(re.findall(r"d,all,uy,[-0-9.]+", text)) != 2: reasons.append("uy cmd count")
    if "asel,s,area,,1$mat,2$amesh,1" not in text: reasons.append("MAT2 partition")
    if "asel,s,area,,2$mat,1$amesh,2" not in text: reasons.append("MAT1 partition")
    if re.search(r"amesh,all", text): reasons.append("amesh,all leak")
    return {"tag": tag, "pass": not reasons, "reasons": reasons, "bc": bc}

manifest = []
for tag, esize in [("M035", 0.35), ("M018", 0.18)]:
    text = build(tag, esize)
    chk = precheck(tag, text)
    p = os.path.join(OUT, f"sw_{tag}.inp")
    if chk["pass"]:
        with open(p, "w", newline="\n") as f: f.write(text)
    elif os.path.exists(p):
        os.remove(p)
    manifest.append(chk)
    print(tag, "esize=%.2f" % esize, "PASS" if chk["pass"] else "BLOCKED", "; ".join(chk["reasons"]))

with open(os.path.join(OUT, "mesh_precheck.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=1)
print("generator done")
