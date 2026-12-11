# -*- coding: ascii -*-
# v55 three-ring axisymmetric diagnostic model generator.
# Units mm/N/MPa. Geometry verified against mechdb node cloud:
#   ring1 11166 z[-8.45,-1.45], ring2 5101 z[-13.45,-6.45] (dz=-5.0),
#   ring3 5292 z[-18.45,-11.45] (dz=-10.0); r 11.00..16.00; apex r=13.50.
# DIAGNOSTIC ONLY: rear support is an ASSUMED rigid reaction face this round;
# output is NOT formal F0. PTFE linear elastic (no TB plasticity).
import os, re, json

OUT = r".\runs\verify\three_ring"
os.makedirs(OUT, exist_ok=True)

CASES = [("D050", -0.050), ("D080", -0.080), ("D120", -0.120)]

GEOM_HEAD = """/prep7
et,1,183
keyopt,1,3,1
mp,ex,1,215000$mp,prxy,1,0.30$mp,dens,1,7.85e-9
mp,ex,2,420$mp,prxy,2,0.40$mp,dens,2,2.17e-9
mp,mu,1,0.08
"""

# ring polygon base coords (r,z), front ring verified vertex-for-vertex.
BASE = [(11.00,-8.45),(11.00,-5.95),(11.00,-3.45),(11.62,-2.95),(12.25,-2.45),
(12.87,-1.95),(13.50,-1.45),(14.13,-1.95),(14.75,-2.45),(15.38,-2.95),
(16.00,-3.45),(16.00,-5.95),(16.00,-8.45),(14.75,-7.45),(13.50,-6.45),
(12.25,-7.45)]

def ring_block(base, dz):
    kk = []
    for i,(r,z) in enumerate(BASE):
        kk.append("k,%d,%.2f,%.2f" % (base+i, r, round(z+dz,2)))
    ln = []
    for i in range(16):
        a = base+i; b = base+(i+1)%16
        ln.append("l,%d,%d" % (a,b))
    return "\n".join(kk), "\n".join(ln)

r1k, r1l = ring_block(100, 0.0)
r2k, r2l = ring_block(200, -5.0)
r3k, r3l = ring_block(300, -10.0)

GEOM = GEOM_HEAD + "\n" + r1k + "\n" + r1l + "\n" + r2k + "\n" + r2l + "\n" + r3k + "\n" + r3l + """
k,501,11.20,-3.133
k,502,13.50,-1.400
k,503,15.80,-3.133
k,504,15.80,0.000
k,505,11.20,0.000
l,501,502$l,502,503$l,503,504$l,504,505$l,505,501
k,601,10.80,-18.45$k,602,11.00,-18.45$k,603,11.00,-1.45$k,604,10.80,-1.45
l,601,602$l,602,603$l,603,604$l,604,601
k,701,16.00,-18.45$k,702,16.20,-18.45$k,703,16.20,-1.45$k,704,16.00,-1.45
l,701,702$l,702,703$l,703,704$l,704,701
lsel,s,line,,1,16$al,all
lsel,s,line,,17,32$al,all
lsel,s,line,,33,48$al,all
lsel,s,line,,49,53$al,all
lsel,s,line,,54,57$al,all
lsel,s,line,,58,61$al,all
allsel,all
esize,0.2500
asel,s,area,,1$mat,2$amesh,1
asel,s,area,,2$mat,2$amesh,2
asel,s,area,,3$mat,2$amesh,3
asel,s,area,,4$mat,1$amesh,4
asel,s,area,,5$mat,1$amesh,5
asel,s,area,,6$mat,1$amesh,6
allsel,all
"""

# pair: (real, contact_type, target_type, contact line, target line, label, note)
# Radial pairs: contact element sits on the guide block boundary (outward normal
# faces the ring), target on the PTFE bore/OD. Diagnostic orientation fix.
PAIRS = [
 (1, 2, 3,  [3,10],   [49,50], "gland_ring1_frontV", "Vface"),
 (2, 4, 5,  [13,16],  [19,26], "ring1_rearV_ring2_frontV", "Vface"),
 (3, 6, 7,  [29,32],  [35,42], "ring2_rearV_ring3_frontV", "Vface"),
 (4, 8, 9,  [1,2],    [55,55], "ring1_inner_shaft", "inner"),
 (5,10,11,  [17,18],  [55,55], "ring2_inner_shaft", "inner"),
 (6,12,13,  [33,34],  [55,55], "ring3_inner_shaft", "inner"),
 (7,14,15,  [11,12],  [61,61], "ring1_outer_housing", "outer"),
 (8,16,17,  [27,28],  [61,61], "ring2_outer_housing", "outer"),
 (9,18,19,  [43,44],  [61,61], "ring3_outer_housing", "outer"),
]

def build_inp(tag, disp):
    o = ["/batch", "/config,noeldb,1",
         "/title,v55 three_ring %s disp=%.3f ASSUMED rigid rear diagnostic" % (tag, disp),
         GEOM]
    # element types
    et = []
    for k,ct,tt,_,_,_,_ in PAIRS:
        et.append("et,%d,172$et,%d,169" % (ct,tt))
    o += et
    # contact pairs
    for k,ct,tt,(c0,c1),(t0,t1),_,_ in PAIRS:
        o.append("lsel,s,line,,%d,%d$nsll,s,1$type,%d$real,%d$esurf" % (c0,c1,ct,k))
        o.append("allsel,all")
        o.append("lsel,s,line,,%d,%d$nsll,s,1$type,%d$real,%d$esurf" % (t0,t1,tt,k))
        o.append("allsel,all")
    # rigid radial guides: shaft/housing guide blocks UX=0
    o.append("asel,s,area,,5$asel,a,area,,6$nsla,s,1$d,all,ux,0")
    o.append("allsel,all")
    # ASSUMED rigid rear reaction: ring3 rear V UY=0
    o.append("lsel,s,line,,45,48$nsll,s,1$cm,N_rear,node$d,all,uy,0")
    o.append("allsel,all")
    # gland top prescribed axial displacement (line 52)
    o.append("lsel,s,line,,52$nsll,s,1$cm,N_glnd,node$d,all,uy,%.4f" % disp)
    o.append("allsel,all")
    o += ["/solu", "antype,static", "nlgeom,on",
          "nsubst,20,60,5", "nropt,full", "outres,all,all",
          "solve", "finish", "/post1", "set,last"]
    # reactions
    o += ["cmsel,s,N_glnd,node", "prrsol", "allsel,all",
          "cmsel,s,N_rear,node", "prrsol", "allsel,all"]
    # gland / rear actual UY probe
    o += ["cmsel,s,N_glnd,node", "nsort,uy,,1",
          "*GET,gymax,SORT,0,MAX", "*GET,gymin,SORT,0,MIN",
          "*CFOPEN,E:/SealFEA_Workspace/v55/verify/three_ring/%s_glnd,txt" % tag,
          "*VWRITE,gymax,gymin", "(2E14.5)", "*CFCLOS", "allsel,all",
          "cmsel,s,N_rear,node", "nsort,uy,,1",
          "*GET,rymax,SORT,0,MAX", "*GET,rymin,SORT,0,MIN",
          "*CFOPEN,E:/SealFEA_Workspace/v55/verify/three_ring/%s_rear,txt" % tag,
          "*VWRITE,rymax,rymin", "(2E14.5)", "*CFCLOS", "allsel,all"]
    # global connectivity + coords for parser
    o += ["nlist,all", "elist,all,all"]
    # per-pair pressure tables
    for k,ct,tt,_,_,lab,_ in PAIRS:
        o.append("esel,s,type,,%d" % ct)
        o.append("etable,prs,CONT,PRES")
        o.append("etable,st,CONT,STAT")
        o.append("etable,gap,CONT,GAP")
        o.append("ssum")
        o.append("pretab,prs,st,gap")
        o.append("allsel,all")
    # per-ring deformation extrema (areas 1,2,3 = PTFE rings)
    for ai, rlab in [(1,"r1"),(2,"r2"),(3,"r3")]:
        o.append("asel,s,area,,%d$nsla,s,1" % ai)
        o.append("nsort,ux,,1$*GET,uxmin,SORT,0,MIN$*GET,uxmax,SORT,0,MAX")
        o.append("nsort,uy,,1$*GET,uymin,SORT,0,MIN$*GET,uymax,SORT,0,MAX")
        o.append("*CFOPEN,E:/SealFEA_Workspace/v55/verify/three_ring/%s_%s,txt" % (tag,rlab))
        o.append("*VWRITE,uxmin,uxmax,uymin,uymax")
        o.append("(4E14.5)")
        o.append("*CFCLOS")
        o.append("allsel,all")
    o.append("finish")
    return "\n".join(o) + "\n"

def precheck(tag, disp, text):
    reasons = []
    lines = text.splitlines()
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
            if bc is None: reasons.append("gland BC unparsable")
            elif abs(bc-disp) > 1e-4: reasons.append("gland BC %.4f != target %.4f" % (bc,disp))
    rear = [ln for ln in lines if "cm,N_rear,node" in ln and "d,all,uy,0" in ln]
    if len(rear) != 1: reasons.append("rear uy=0 line count=%d" % len(rear))
    ux = [ln for ln in lines if "d,all,ux,0" in ln]
    if len(ux) != 1: reasons.append("ux=0 guide line count=%d" % len(ux))
    uy_cmds = re.findall(r"d,all,uy,[-0-9.]+", text)
    if len(uy_cmds) != 2: reasons.append("uy DOF command count=%d (expect 2)" % len(uy_cmds))
    for a in (1,2,3):
        if ("asel,s,area,,%d$mat,2$amesh,%d" % (a,a)) not in text:
            reasons.append("area%d MAT2 partition missing" % a)
    for a in (4,5,6):
        if ("asel,s,area,,%d$mat,1$amesh,%d" % (a,a)) not in text:
            reasons.append("area%d MAT1 partition missing" % a)
    if re.search(r"amesh,all", text): reasons.append("leaking amesh,all present")
    if "mp,ex,1,215000" not in text: reasons.append("steel EX missing")
    if "mp,ex,2,420" not in text: reasons.append("PTFE EX missing")
    if "tb," in text.lower(): reasons.append("plasticity TB table present")
    n172 = text.count("172"); n169 = text.count("169")
    if n172 < 9: reasons.append("contact 172 count=%d" % n172)
    if n169 < 9: reasons.append("target 169 count=%d" % n169)
    return {"tag": tag, "target_mm": disp, "bc_mm": bc,
            "pass": len(reasons)==0, "reasons": reasons}

manifest = []
for tag, disp in CASES:
    text = build_inp(tag, disp)
    chk = precheck(tag, disp, text)
    inp_path = os.path.join(OUT, "tr_%s.inp" % tag)
    if chk["pass"]:
        with open(inp_path, "w", newline="\n") as f:
            f.write(text)
    else:
        if os.path.exists(inp_path): os.remove(inp_path)
    manifest.append(chk)
    print(tag, "disp=%.3f" % disp, "PASS" if chk["pass"] else "BLOCKED",
          "; ".join(chk["reasons"]))

with open(os.path.join(OUT, "precheck_manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=1, ensure_ascii=False)
print("generator done")
