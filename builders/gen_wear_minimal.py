# -*- coding: ascii -*-
# Wear phase 1: minimal single V-ring <-> shaft axisymmetric contact model.
# Units mm/N/MPa. Reuses the verified ring polygon from gen_three_ring.py.
# DIAGNOSTIC ONLY: rear V is constrained UY=0 (assumed rigid reaction);
# outputs are NOT formal F0. Formal 3.239M model SOLVE_ENABLED stays False.
#
# Geometry (r,z), ring front face toward +Y (gland), rear V toward -Y.
import os, re, json, glob

OUT = r".\runs\verify\wear"
os.makedirs(OUT, exist_ok=True)

CASES = [("W050", -0.050), ("W080", -0.080), ("W120", -0.120)]

GEOM_HEAD = """/prep7
et,1,183
keyopt,1,3,1
mp,ex,1,215000$mp,prxy,1,0.30$mp,dens,1,7.85e-9$mp,mu,1,0.08
mp,ex,2,420$mp,prxy,2,0.40$mp,dens,2,2.17e-9$mp,mu,2,0.08
mp,ex,3,215000$mp,prxy,3,0.30$mp,dens,3,7.85e-9$mp,mu,3,0.0
"""

# ring polygon (r,z), verified vertex-for-vertex against mechdb node cloud.
BASE = [(11.00,-8.45),(11.00,-5.95),(11.00,-3.45),(11.62,-2.95),(12.25,-2.45),
(12.87,-1.95),(13.50,-1.45),(14.13,-1.95),(14.75,-2.45),(15.38,-2.95),
(16.00,-3.45),(16.00,-5.95),(16.00,-8.45),(14.75,-7.45),(13.50,-6.45),
(12.25,-7.45)]

def ring_keys():
    kk = []
    for i,(r,z) in enumerate(BASE):
        kk.append("k,%d,%.2f,%.2f" % (100+i, r, z))
    ln = []
    for i in range(16):
        ln.append("l,%d,%d" % (100+i, 100+(i+1)%16))
    return "\n".join(kk), "\n".join(ln)

rk, rl = ring_keys()

GEOM = GEOM_HEAD + "\n" + rk + "\n" + rl + """
k,601,10.80,-8.45$k,602,11.00,-8.45$k,603,11.00,-1.45$k,604,10.80,-1.45
l,601,602$l,602,603$l,603,604$l,604,601
k,701,16.00,-8.45$k,702,16.20,-8.45$k,703,16.20,-1.45$k,704,16.00,-1.45
l,701,702$l,702,703$l,703,704$l,704,701
k,501,11.20,-3.133
k,502,13.50,-1.400
k,503,15.80,-3.133
k,504,15.80,0.000
k,505,11.20,0.000
l,501,502$l,502,503$l,503,504$l,504,505$l,505,501
lsel,s,line,,1,16$al,all
lsel,s,line,,17,20$al,all
lsel,s,line,,21,24$al,all
lsel,s,line,,25,29$al,all
allsel,all
esize,0.2500
asel,s,area,,1$mat,2$amesh,1
asel,s,area,,2$mat,1$amesh,2
asel,s,area,,3$mat,1$amesh,3
asel,s,area,,4$mat,1$amesh,4
allsel,all
"""

# pairs: real, contact type, target type, contact lines, target line, label
PAIRS = [
 (1, 2, 3,  [1,2],    18, "bore_shaft_WEAR", "frictional"),
 (2, 4, 5,  [11,12],  24, "OD_housing",       "frictionless"),
 (3, 6, 7,  [25,26],  None,"gland_ringV",     "frictional"),
]
# W3 target: ring front V lines 3..10 (contact = gland V face).
W3_TARGET = list(range(3,11))

def build_inp(tag, disp):
    o = ["/batch", "/config,noeldb,1",
         "/title,wear minimal %s disp=%.3f ASSUMED rigid rear diagnostic" % (tag, disp),
         GEOM]
    for k,ct,tt,_,_,_,_ in PAIRS:
        o.append("et,%d,172$et,%d,169" % (ct,tt))
    # W1 bore-shaft (wear pair)
    o.append("lsel,s,line,,1,2$nsll,s,1$type,2$real,1$esurf")
    o.append("allsel,all")
    o.append("lsel,s,line,,18,18$nsll,s,1$type,3$real,1$esurf")
    o.append("allsel,all")
    # W2 OD-housing, frictionless (mat3) to avoid the identified OD friction instability
    o.append("lsel,s,line,,11,12$nsll,s,1$type,4$real,2$esurf")
    o.append("esel,s,type,,4$emodif,all,mat,3$allsel,all")
    o.append("lsel,s,line,,24,24$nsll,s,1$type,5$real,2$esurf")
    o.append("allsel,all")
    # W3 gland V -> ring front V
    o.append("lsel,s,line,,25,26$nsll,s,1$type,6$real,3$esurf")
    o.append("allsel,all")
    o.append("lsel,s,line,,3,10$nsll,s,1$type,7$real,3$esurf")
    o.append("allsel,all")
    # rigid radial guides: shaft/housing blocks UX=0
    o.append("asel,s,area,,2$asel,a,area,,3$nsla,s,1$d,all,ux,0")
    o.append("allsel,all")
    # ASSUMED rigid rear reaction: ring rear V UY=0
    o.append("lsel,s,line,,13,16$nsll,s,1$cm,N_rear,node$d,all,uy,0")
    o.append("allsel,all")
    # gland top prescribed axial displacement (line 28 = 504-505)
    o.append("lsel,s,line,,28$nsll,s,1$cm,N_glnd,node$d,all,uy,%.4f" % disp)
    o.append("allsel,all")
    o += ["/solu", "antype,static", "nlgeom,on",
          "nsubst,20,60,5", "nropt,full", "outres,all,all",
          "solve", "finish", "/post1", "set,last"]
    o += ["cmsel,s,N_glnd,node", "prrsol", "allsel,all",
          "cmsel,s,N_rear,node", "prrsol", "allsel,all"]
    # per-pair pressure / status / gap / friction / slip tables
    for ct,lab in [(2,"W1_bore"),(4,"W2_OD"),(6,"W3_gland")]:
        o.append("esel,s,type,,%d" % ct)
        o.append("etable,prs,CONT,PRES")
        o.append("etable,st,CONT,STAT")
        o.append("etable,gap,CONT,GAP")
        o.append("etable,fr,CONT,SFRIC")
        o.append("etable,sl,CONT,SLIDE")
        o.append("ssum")
        o.append("pretab,prs,st,gap,fr,sl")
        o.append("allsel,all")
    # ring deformation extrema (area 1)
    o.append("asel,s,area,,1$nsla,s,1")
    o.append("nsort,ux,,1$*GET,uxmin,SORT,0,MIN$*GET,uxmax,SORT,0,MAX")
    o.append("nsort,uy,,1$*GET,uymin,SORT,0,MIN$*GET,uymax,SORT,0,MAX")
    o.append("*CFOPEN,E:/SealFEA_Workspace/v55/verify/wear/%s_ring,txt" % tag)
    o.append("*VWRITE,uxmin,uxmax,uymin,uymax")
    o.append("(4E14.5)")
    o.append("*CFCLOS")
    o.append("allsel,all")
    o += ["nlist,all", "elist,all,all", "finish"]
    return "\n".join(o) + "\n"

def precheck(tag, disp, text):
    reasons = []
    # geometry keys
    for k in range(100,116):
        if "k,%d," % k not in text: reasons.append("missing ring key %d" % k)
    for k in (601,602,603,604,701,702,703,704,501,502,503,504,505):
        if "k,%d," % k not in text: reasons.append("missing key %d" % k)
    # three pairs
    if text.count("172") < 3: reasons.append("contact 172 count=%d" % text.count("172"))
    if text.count("169") < 3: reasons.append("target 169 count=%d" % text.count("169"))
    # BCs
    if "cm,N_glnd,node" not in text: reasons.append("gland component missing")
    if "cm,N_rear,node" not in text: reasons.append("rear component missing")
    if "d,all,ux,0" not in text: reasons.append("guide UX=0 missing")
    m = re.search(r"d,all,uy,(-?[0-9.]+)", [l for l in text.splitlines() if "N_glnd" in l][0])
    bc = float(m.group(1)) if m else None
    if bc is None or abs(bc-disp) > 1e-4: reasons.append("gland BC != target")
    if "mp,ex,2,420" not in text: reasons.append("PTFE EX missing")
    if "mp,ex,1,215000" not in text: reasons.append("steel EX missing")
    if "tb," in text.lower(): reasons.append("plasticity TB present")
    if re.search(r"amesh,all", text): reasons.append("leaking amesh,all")
    # wear pair target line 18 at r=11.00, OD target line 24 at r=16.00
    if "lsel,s,line,,18,18" not in text: reasons.append("W1 target line18 missing")
    if "lsel,s,line,,24,24" not in text: reasons.append("W2 target line24 missing")
    return {"tag": tag, "target_mm": disp, "bc_mm": bc,
            "pass": len(reasons)==0, "reasons": reasons}

manifest = []
for tag, disp in CASES:
    text = build_inp(tag, disp)
    chk = precheck(tag, disp, text)
    inp_path = os.path.join(OUT, "wm_%s.inp" % tag)
    if chk["pass"]:
        # clean old solve products but keep .inp
        prefix = "wm_%s" % tag.lower()
        for pat in ("*.rst","*.db","*.err","*.out","*.log","*.esav","*.osav",
                    "*.full","*.rdb","*.r001","*.DSP","*.stat","*.txt"):
            for f in glob.glob(os.path.join(OUT, prefix + pat)):
                if not f.lower().endswith(".inp"):
                    try: os.remove(f)
                    except OSError: pass
        with open(inp_path, "w", newline="\n") as f:
            f.write(text)
    else:
        if os.path.exists(inp_path): os.remove(inp_path)
    manifest.append(chk)
    print(tag, "disp=%.3f" % disp, "PASS" if chk["pass"] else "BLOCKED",
          "; ".join(chk["reasons"]))

with open(os.path.join(OUT, "wear_precheck_manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=1, ensure_ascii=False)
print("generator done")
