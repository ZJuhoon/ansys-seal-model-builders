# -*- coding: utf-8 -*-
import os, re, json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = r".\runs\verify\stress_v2"
REP = r".\runs\reports"
TAGS = ["D100", "D120"]
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:E[-+]?\d+)?"
BAD = ("NODE", "STAT", "CURRENT", "ELEMENT", "MAPDL", "TITLE=", "LOAD STEP", "TIME/FREQ",
       "THE FOLLOWING", "DSYS", "POST1", "ELEM", "MINIMUM", "MAXIMUM", "VALUE", "STORE",
       "OPENED", "COMMAND", "PRINT", "SELECT", "SUMMARY")

def nums(s): return [float(x) for x in re.findall(NUM, s)]
def row(line, ncol):
    if any(b in line for b in BAD): return None
    m = re.match(r"^\s*(\d{1,6})\s+(.+)$", line)
    if not m: return None
    t = nums(m.group(2))
    return (int(m.group(1)), t) if len(t) >= ncol else None

# undeformed ring polygon (keypoints 101..116)
poly = [(11.00,-8.45),(11.00,-5.95),(11.00,-3.45),(11.62,-2.95),(12.25,-2.45),
        (12.87,-1.95),(13.50,-1.45),(14.13,-1.95),(14.75,-2.45),(15.38,-2.95),
        (16.00,-3.45),(16.00,-5.95),(16.00,-8.45),(14.75,-7.45),(13.50,-6.45),
        (12.25,-7.45),(11.00,-8.45)]

def parse(tag):
    lines = open(os.path.join(OUT, f"ex_{tag}.out"), encoding="utf-8", errors="replace").read().splitlines()
    nl = [i for i,l in enumerate(lines) if "LIST ALL SELECTED NODES" in l]
    pe = [i for i,l in enumerate(lines) if "PRINT ELEMENT TABLE" in l]
    def nlist(a,b):
        m={}
        for l in lines[a:b]:
            r=row(l,2)
            if r: m[r[0]]=(r[1][0],r[1][1])
        return m
    c=nlist(nl[0]+1,nl[1]); r=nlist(nl[1]+1,pe[0])
    ring=[]
    for l in lines[pe[0]:pe[1] if len(pe)>1 else len(lines)]:
        if "MINIMUM VALUES" in l: break
        rr=row(l,8)
        if rr:
            t=rr[1]; ring.append({"xc":t[6],"yc":t[7],"seqv":t[0],"elem":rr[0]})
    pu=next(i for i,l in enumerate(lines) if "PRINT U" in l)
    u={}
    for l in lines[pu:pe[1] if len(pe)>1 else len(lines)]:
        rr=row(l,2)
        if rr: u[rr[0]]=(rr[1][0],rr[1][1])
    contact=[]
    for l in lines[pe[-1]:]:
        if "MINIMUM VALUES" in l: break
        rr=row(l,3)
        if rr: contact.append({"xc":rr[1][2],"prs":rr[1][0],"st":rr[1][1]})
    return c, r, ring, u, contact

fig, axes = plt.subplots(2, 2, figsize=(12, 9))
for ri, tag in enumerate(TAGS):
    c, r, ring, u, contact = parse(tag)
    rec = next(x for x in json.load(open(os.path.join(OUT,"stress_v2.json"),encoding="utf-8")) if x["tag"]==tag)
    # left: contact pressure vs radius
    ax = axes[ri,0]
    xs = [x["xc"] for x in contact]; ps = [x["prs"] for x in contact]
    ax.bar(xs, ps, width=0.07, color="#c0504d", alpha=0.85)
    ax.axvline(13.50, ls="--", color="k", lw=0.8, label="V apex r=13.50")
    ax.set_xlabel("radius r (mm)"); ax.set_ylabel("contact pressure (MPa)")
    ax.set_title(f"{tag}  contact pressure along V face  (pmax={rec['prs_max']:.2f} MPa, closed={rec['n_closed']})")
    ax.legend(fontsize=8); ax.grid(alpha=0.25)

    # right: ring SEQV centroids + deformed outline
    ax = axes[ri,1]
    rx = [x["xc"] for x in ring]; ry=[x["yc"] for x in ring]; rs=[x["seqv"] for x in ring]
    sc = ax.scatter(rx, ry, c=rs, cmap="turbo", s=18, edgecolors="none")
    px=[p[0] for p in poly]; py=[p[1] for p in poly]
    ax.plot(px, py, "k-", lw=1.0, alpha=0.6)
    # deformed contact + rear chains
    for nodes, col in [(c,"#1f77b4"), (r,"#2ca02c")]:
        d = sorted([(nodes[n][0]+u[n][0], nodes[n][1]+u[n][1]) for n in nodes if n in u])
        if d:
            dx=[p[0] for p in d]; dy=[p[1] for p in d]
            ax.plot(dx, dy, "-", color=col, lw=1.4)
    loc = rec["seqv_max_loc"]
    ax.annotate(f"max SEQV {rec['seqv_max']:.2f} MPa\nr={loc['xc']:.2f}, y={loc['yc']:.2f}",
                xy=(loc["xc"], loc["yc"]), xytext=(loc["xc"]+0.6, loc["yc"]-1.6),
                fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_xlabel("radius r (mm)"); ax.set_ylabel("axial y (mm)")
    ax.set_title(f"{tag}  PTFE bulk SEQV (element centroid)  mean={rec['seqv_mean']:.2f} MPa")
    ax.set_aspect("equal"); ax.grid(alpha=0.25)
    fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.04, label="SEQV MPa")

fig.tight_layout()
for p in [OUT, REP]:
    fig.savefig(os.path.join(p, "stress_v2_deform_pressure.png"), dpi=130)
print("plot saved")
