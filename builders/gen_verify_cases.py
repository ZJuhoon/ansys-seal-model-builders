# -*- coding: ascii -*-
# Generate axisymmetric diagnostic MAPDL inputs for v55 small contact model.
# Units: mm / N / MPa. Diagnostic assumptions are labeled in the report;
# results are NOT the formal F0. No offset / AdjustToTouch / forced Bonded.
import os

VERIFY = r".\runs\verify"
os.makedirs(VERIFY, exist_ok=True)

# gland axial displacement (mm), negative = toward packing
CASES = [("-04", -0.04), ("-05", -0.05), ("-06", -0.06), ("-08", -0.08)]

GEOM = """
/prep7
et,1,183
keyopt,1,3,1
mp,ex,1,215000$mp,prxy,1,0.30$mp,dens,1,7.85e-9
mp,ex,2,420$mp,prxy,2,0.40$mp,dens,2,2.17e-9
mp,mu,1,0.08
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
a,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116
asel,s,area,,1$mat,2
k,201,11.00,-13.45
k,202,11.00,-10.95
k,203,11.00,-8.45
k,204,11.62,-7.95
k,205,12.25,-7.45
k,206,12.87,-6.95
k,207,13.50,-6.45
k,208,14.13,-6.95
k,209,14.75,-7.45
k,210,15.38,-7.95
k,211,16.00,-8.45
k,212,16.00,-10.95
k,213,16.00,-13.45
k,214,14.75,-12.45
k,215,13.50,-11.45
k,216,12.25,-12.45
a,201,202,203,204,205,206,207,208,209,210,211,212,213,214,215,216
asel,s,area,,2$mat,2
k,301,11.00,-18.45
k,302,11.00,-15.95
k,303,11.00,-13.45
k,304,11.62,-12.95
k,305,12.25,-12.45
k,306,12.87,-11.95
k,307,13.50,-11.45
k,308,14.13,-11.95
k,309,14.75,-12.45
k,310,15.38,-12.95
k,311,16.00,-13.45
k,312,16.00,-15.95
k,313,16.00,-18.45
k,314,14.75,-17.45
k,315,13.50,-16.45
k,316,12.25,-17.45
a,301,302,303,304,305,306,307,308,309,310,311,312,313,314,315,316
asel,s,area,,3$mat,2
k,401,11.15,-28.00
k,402,15.85,-28.00
k,403,15.85,-16.45
k,404,11.15,-16.45
a,401,402,403,404
asel,s,area,,4$mat,1
k,501,11.20,-3.133
k,502,13.50,-1.400
k,503,15.80,-3.133
k,504,15.80,0.000
k,505,11.20,0.000
a,501,502,503,504,505
asel,s,area,,5$mat,1
allsel,all
esize,0.30
amesh,all
"""

PAIRS = [
    # real, contact area, contact y band, target area, target y band
    (1, 5, (-3.20, -1.35), 1, (-3.50, -1.40)),
    (2, 1, (-8.50, -6.40), 2, (-8.50, -6.40)),
    (3, 2, (-13.50, -11.40), 3, (-13.50, -11.40)),
    (4, 3, (-18.50, -16.40), 4, (-16.60, -16.30)),
]
XBAND = (11.05, 15.95)

def node_sel(area, yband):
    ylo, yhi = yband
    xlo, xhi = XBAND
    return (
        "asel,s,area,,%d\n"
        "nsla,s,1\n"
        "nsel,r,loc,y,%.3f,%.3f\n"
        "nsel,r,loc,x,%.3f,%.3f\n" % (area, ylo, yhi, xlo, xhi)
    )

def contact_block(real, ca, cb, ta, tb):
    return (
        node_sel(ca, cb) +
        "type,2$real,%d$mat,1$esurf\n" % real +
        node_sel(ta, tb) +
        "type,3$real,%d$esurf\n" % real
    )

def build_case(tag, disp):
    out = []
    out.append("/batch")
    out.append("/config,noeldb,1")
    out.append("/title,v55 verify case %s disp=%.2f mm" % (tag, disp))
    out.append(GEOM)
    out.append("et,2,172$et,3,169")
    for real, ca, cb, ta, tb in PAIRS:
        out.append(contact_block(real, ca, cb, ta, tb))
    out.append("allsel,all")
    out.append("asel,s,area,,4$nsla,s,1$nsel,r,loc,y,-28.10,-27.90$d,all,uy,0")
    out.append("asel,s,area,,1,3$nsla,s,1$nsel,r,loc,x,10.95,11.05$d,all,ux,0")
    out.append("asel,s,area,,5$nsla,s,1$nsel,r,loc,y,-0.10,0.10$cm,N_glnd,node$d,all,uy,%.4f" % disp)
    out.append("allsel,all")
    out.append("/solu")
    out.append("antype,static")
    out.append("nlgeom,on")
    out.append("nsubst,15,40,5")
    out.append("nropt,full")
    out.append("outres,all,all")
    out.append("solve")
    out.append("finish")
    out.append("/post1")
    out.append("set,last")
    out.append("cmsel,s,N_glnd,node")
    out.append("fsum")
    out.append("*GET,fz_glnd,FSUM,0,FY")
    out.append("*CFOPEN,E:/SealFEA_Workspace/v55/verify/sum_%s,txt" % tag)
    out.append("*VWRITE,'disp_mm',fz_glnd")
    out.append("(A,2X,E12.5)")
    out.append("*CFCLOS")
    for real, _, _, _, _ in PAIRS:
        out.append("esel,s,real,,%d" % real)
        out.append("etable,prs,PRES")
        out.append("etable,st,STAT")
        out.append("*GET,prmax,ELEM,0,ETAB,MAX,prs")
        out.append("*GET,pravg,ELEM,0,ETAB,AVG,prs")
        out.append("*GET,nce,elem,0,count")
        out.append("*CFOPEN,E:/SealFEA_Workspace/v55/verify/ct_%s_%d,txt" % (tag, real))
        out.append("*VWRITE,%d,nce,prmax,pravg" % real)
        out.append("(A,2I10,2E14.5)")
        out.append("*CFCLOS")
    out.append("allsel,all")
    out.append("asel,s,area,,1$nsla,s,1")
    out.append("*GET,uy_max,NODE,0,UY,MAX")
    out.append("*GET,uy_min,NODE,0,UY,MIN")
    out.append("*GET,ux_max,NODE,0,UX,MAX")
    out.append("*GET,ux_min,NODE,0,UX,MIN")
    out.append("*CFOPEN,E:/SealFEA_Workspace/v55/verify/deform_%s,txt" % tag)
    out.append("*VWRITE,uy_max,uy_min,ux_max,ux_min")
    out.append("(4E14.5)")
    out.append("*CFCLOS")
    out.append("finish")
    path = os.path.join(VERIFY, "case_%s.inp" % tag)
    with open(path, "w") as f:
        f.write("\n".join(out))
    print("wrote", path)

for tag, disp in CASES:
    build_case(tag, disp)
print("done")
