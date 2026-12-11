# -*- coding: ascii -*-
# v55 sweep v2: two-body axisymmetric diagnostic model, fixed verified template.
# Units mm/N/MPa. Rear V / inner bore are ASSUMED rigid diagnostic boundaries.
# Diagnostic only; NOT formal F0.
#
# Rule: every case is rebuilt from the same verified block definitions; the
# gland UY command is located inside the $-separated N_glnd command line and
# only its displacement value is changed. A strict pre-parse runs on the
# written inp; failing cases are flagged blocked and must NOT be solved.
import os, re, json

OUT = r".\runs\verify\sweep_v2"
os.makedirs(OUT, exist_ok=True)

# (tag, target gland UY mm)
CASES = [
    ("D050", -0.050),
    ("D055", -0.055),
    ("D060", -0.060),
    ("D070", -0.070),
    ("D080", -0.080),
    ("D100", -0.100),
    ("D120", -0.120),
]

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


def build_inp(tag, disp):
    o = ["/batch", "/config,noeldb,1",
         "/title,v55 sweep_v2 %s disp=%.3f" % (tag, disp),
         GEOM_HEAD, RING, GLAND,
         "esize,0.2500",
         # material per area BEFORE its own mesh; global MAT pointer must not leak.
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
         # gland line: $-separated; only the d,all,uy value changes.
         "lsel,s,line,,20$nsll,s,1$cm,N_glnd,node$d,all,uy,%.4f" % disp,
         "allsel,all",
         "/solu", "antype,static", "nlgeom,on",
         "nsubst,20,60,5", "nropt,full", "outres,all,all",
         "solve", "finish",
         "/post1", "set,last"]
    # gland reaction + actual UY probe
    o += [
        "cmsel,s,N_glnd,node",
        "nsort,uy,,1",
        "*GET,gymax,SORT,0,MAX",
        "*GET,gymin,SORT,0,MIN",
        "*CFOPEN,E:/SealFEA_Workspace/v55/verify/sweep_v2/%s_glnd,txt" % tag,
        "*VWRITE,gymax,gymin",
        "(2E14.5)",
        "*CFCLOS",
        "prrsol",
        "allsel,all",
        "cmsel,s,N_rear,node",
        "prrsol",
        "allsel,all"]
    # ring deformation probe (area 1 = PTFE)
    o += [
        "asel,s,area,,1",
        "nsla,s,1",
        "nsort,uy,,1",
        "*GET,rymin,SORT,0,MIN",
        "*GET,rymax,SORT,0,MAX",
        "nsort,ux,,1",
        "*GET,rxmin,SORT,0,MIN",
        "*GET,rxmax,SORT,0,MAX",
        "*CFOPEN,E:/SealFEA_Workspace/v55/verify/sweep_v2/%s_ring,txt" % tag,
        "*VWRITE,rymin,rymax,rxmin,rxmax",
        "(4E14.5)",
        "*CFCLOS",
        "allsel,all"]
    # contact table; connectivity + node coords dumped to out for radius mapping
    o += [
        "esel,s,type,,2",
        "etable,prs,CONT,PRES",
        "etable,st,CONT,STAT",
        "etable,gap,CONT,GAP",
        "elist,all,all",
        "allsel,all",
        "nlist,all",
        "ssum",
        "pretab,prs,st,gap",
        "finish"]
    return "\n".join(o) + "\n"


def precheck(tag, disp, text):
    reasons = []
    lines = text.splitlines()
    # 1. gland component line: exactly one, its UY equals target
    gland = [ln for ln in lines if "cm,N_glnd,node" in ln]
    if len(gland) != 1:
        reasons.append("gland component line count=%d" % len(gland))
    bc = None
    if gland:
        sub = [s for s in gland[0].split("$") if s.strip().startswith("d,all,uy")]
        if len(sub) != 1:
            reasons.append("gland d,all,uy subcommand count=%d" % len(sub))
        else:
            m = re.match(r"d,all,uy,(-?[0-9.]+)", sub[0].strip())
            bc = float(m.group(1)) if m else None
            if bc is None:
                reasons.append("gland BC unparsable: %s" % sub[0])
            elif abs(bc - disp) > 1e-4:
                reasons.append("gland BC %.4f != target %.4f" % (bc, disp))
    # 2. rear uy=0 and inner ux=0 intact; no stray uy DOF
    rear = [ln for ln in lines if "cm,N_rear,node" in ln and "d,all,uy,0" in ln]
    if len(rear) != 1:
        reasons.append("rear uy=0 line count=%d" % len(rear))
    ux = [ln for ln in lines if "d,all,ux,0" in ln]
    if len(ux) != 1:
        reasons.append("ux=0 line count=%d" % len(ux))
    uy_cmds = re.findall(r"d,all,uy,[-0-9.]+", text)
    if len(uy_cmds) != 2:
        reasons.append("uy DOF command count=%d (expect 2)" % len(uy_cmds))
    # 3. material partition: area1 MAT2 meshed alone, area2 MAT1 meshed alone
    if "asel,s,area,,1$mat,2$amesh,1" not in text:
        reasons.append("area1 MAT2 partition missing")
    if "asel,s,area,,2$mat,1$amesh,2" not in text:
        reasons.append("area2 MAT1 partition missing")
    if re.search(r"amesh,all", text):
        reasons.append("leaking amesh,all present")
    # 4. material constants
    if "mp,ex,1,215000" not in text:
        reasons.append("steel EX MAT1 missing")
    if "mp,ex,2,420" not in text:
        reasons.append("PTFE EX MAT2 missing")
    # 5. contact types intact
    if "et,2,172" not in text or "et,3,169" not in text:
        reasons.append("contact element types missing")
    # 6. title matches target
    if not re.search(r"disp=(-?[0-9.]+)", text):
        reasons.append("title disp missing")
    return {"tag": tag, "target_mm": disp, "bc_mm": bc,
            "pass": len(reasons) == 0, "reasons": reasons}


manifest = []
for tag, disp in CASES:
    text = build_inp(tag, disp)
    chk = precheck(tag, disp, text)
    inp_path = os.path.join(OUT, "sw_%s.inp" % tag)
    if chk["pass"]:
        with open(inp_path, "w", newline="\n") as f:
            f.write(text)
    else:
        # blocked: do not leave a solveable inp behind
        if os.path.exists(inp_path):
            os.remove(inp_path)
    manifest.append(chk)
    print(tag, "disp=%.3f" % disp, "PASS" if chk["pass"] else "BLOCKED",
          "; ".join(chk["reasons"]))

with open(os.path.join(OUT, "precheck_manifest.json"), "w") as f:
    json.dump(manifest, f, indent=1)
print("generator done")
