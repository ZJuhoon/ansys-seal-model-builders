# -*- coding: ascii -*-
# Parse v55 three-ring diagnostic outputs. Read-only over existing outputs.
# Per-pair contact pressure stats; axial reaction balance. Diagnostic only.
import os, re, json, csv, math

OUT = r".\runs\verify\three_ring"
TAGS = ["D050", "D080", "D120"]
PAIRS = [
 (1, "gland_ring1_frontV", "Vface"),
 (2, "ring1_rearV_ring2_frontV", "Vface"),
 (3, "ring2_rearV_ring3_frontV", "Vface"),
 (4, "ring1_inner_shaft", "inner"),
 (5, "ring2_inner_shaft", "inner"),
 (6, "ring3_inner_shaft", "inner"),
 (7, "ring1_outer_housing", "outer"),
 (8, "ring2_outer_housing", "outer"),
 (9, "ring3_outer_housing", "outer"),
]

def fnum(s):
    try: return float(s)
    except: return None

records = []
for tag in TAGS:
    inp = os.path.join(OUT, "tr_%s.inp" % tag)
    out = os.path.join(OUT, "tr_%s.out" % tag.lower())
    rst = os.path.join(OUT, "tr_%s.rst" % tag.lower())
    rec = {"tag": tag, "pairs": {}}

    it = open(inp, encoding="utf-8", errors="replace").read()
    mt = re.search(r"disp=(-?[0-9.]+)", it)
    rec["target_mm"] = fnum(mt.group(1)) if mt else None
    gl = [ln for ln in it.splitlines() if "cm,N_glnd,node" in ln]
    mb = re.search(r"d,all,uy,(-?[0-9.]+)", gl[0]) if gl else None
    rec["bc_mm"] = fnum(mb.group(1)) if mb else None

    glp = open(os.path.join(OUT, "%s_glnd.txt" % tag)).read().split()
    rec["gland_uy_max"] = fnum(glp[0]); rec["gland_uy_min"] = fnum(glp[1])
    rgp = open(os.path.join(OUT, "%s_rear.txt" % tag)).read().split()
    rec["rear_uy_max"] = fnum(rgp[0]); rec["rear_uy_min"] = fnum(rgp[1])

    ot = open(out, encoding="utf-8", errors="replace").read().splitlines()
    me = [l for l in ot if "NUMBER OF ERROR" in l]
    rec["n_error"] = int(re.search(r"=\s*(\d+)", me[0]).group(1)) if me else None
    rec["converged"] = (any("SOLUTION CONVERGED AFTER" in l for l in ot)
                        and not any("SOLUTION NOT CONVERGED" in l or "DOES NOT CONVERGE" in l for l in ot))
    subs = [int(m.group(1)) for l in ot
            for m in [re.match(r".*SUBSTEP\s+(\d+)\s+COMPLETED", l)] if m]
    rec["max_substep"] = max(subs) if subs else None

    vals = [l for l in ot if re.match(r"\s*VALUE\s", l)]
    def fy(line):
        t = line.split()
        return fnum(t[2]) if len(t) >= 3 else None
    rec["gland_FY"] = fy(vals[0]) if len(vals) > 0 else None
    rec["rear_FY"] = fy(vals[1]) if len(vals) > 1 else None
    if rec["gland_FY"] is not None and rec["rear_FY"] is not None:
        rec["balance_diff_N"] = round(abs(abs(rec["gland_FY"]) - abs(rec["rear_FY"])), 4)
    else:
        rec["balance_diff_N"] = None

    # nodes
    nodes = {}
    i_nl = next((i for i, l in enumerate(ot) if "LIST ALL SELECTED NODES" in l), None)
    i_el0 = next((i for i, l in enumerate(ot) if "LIST ALL SELECTED ELEMENTS" in l), i_nl+4000)
    if i_nl is not None:
        for l in ot[i_nl:i_el0]:
            m = re.match(r"\s*(\d+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)", l)
            if m:
                nodes[int(m.group(1))] = (fnum(m.group(2)), fnum(m.group(3)))

    # elements: ELEM MAT TYP REL ESY SEC TSHA NODES
    elems = {}
    i_el = next((i for i, l in enumerate(ot) if "LIST ALL SELECTED ELEMENTS" in l), None)
    if i_el is not None:
        for l in ot[i_el:i_el+6000]:
            tok = l.split()
            if len(tok) >= 8 and tok[0].isdigit():
                try:
                    eid = int(tok[0]); typ = int(tok[2]); rel = int(tok[3])
                    ns = [int(x) for x in tok[7:]]
                    elems[eid] = (typ, rel, ns)
                except ValueError:
                    pass

    # per-pair pretab blocks
    blocks = []
    for i, l in enumerate(ot):
        if "PRINT ELEMENT TABLE ITEMS PER ELEMENT" in l:
            blocks.append(i)
    for k, label, kind in PAIRS:
        stat = {"label": label, "kind": kind, "n_elem": 0, "n_closed": 0,
                "pmax": None, "pmin_closed": None, "pmean_closed": None,
                "pweighted_closed": None, "closed_r": [None, None],
                "closed_z": [None, None], "closed": []}
        if k-1 < len(blocks):
            start = blocks[k-1]
            end = next((j for j in range(start+1, len(ot)) if "MINIMUM VALUES" in ot[j]), start+40)
            rows = []
            for l in ot[start:end]:
                m = re.match(r"\s*(\d+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)", l)
                if m:
                    rows.append((int(m.group(1)), fnum(m.group(2)), fnum(m.group(3))))
            stat["n_elem"] = len(rows)
            closed = []
            for eid, prs, st in rows:
                if prs is not None and prs > 1e-6:
                    typ, rel, ns = elems.get(eid, (None, None, []))
                    coords = [nodes[n] for n in ns if n in nodes]
                    if coords:
                        r = sum(c[0] for c in coords)/len(coords)
                        z = sum(c[1] for c in coords)/len(coords)
                        # segment length from two farthest nodes
                        L = 0.0
                        if len(coords) >= 2:
                            L = max(math.hypot(a[0]-b[0], a[1]-b[1])
                                    for a in coords for b in coords)
                        closed.append({"eid": eid, "p": prs, "st": st,
                                       "r": round(r,3), "z": round(z,3), "L": round(L,4)})
            stat["n_closed"] = len(closed)
            if closed:
                ps = [c["p"] for c in closed]
                stat["pmax"] = round(max(ps), 4)
                stat["pmin_closed"] = round(min(ps), 4)
                stat["pmean_closed"] = round(sum(ps)/len(ps), 4)
                ws = [max(c["L"],1e-6)*max(c["r"],1e-6) for c in closed]
                wsum = sum(ws)
                stat["pweighted_closed"] = round(sum(c["p"]*w for c,w in zip(closed,ws))/wsum, 4)
                rs = [c["r"] for c in closed]; zs = [c["z"] for c in closed]
                stat["closed_r"] = [round(min(rs),3), round(max(rs),3)]
                stat["closed_z"] = [round(min(zs),3), round(max(zs),3)]
                stat["closed"] = closed
        rec["pairs"][label] = stat

    reasons = []
    if rec["n_error"] != 0: reasons.append("error=%s" % rec["n_error"])
    if not rec["converged"]: reasons.append("not converged")
    if rec["gland_uy_min"] is not None and abs(rec["gland_uy_min"]-rec["target_mm"]) > 1e-3:
        reasons.append("uy_act=%s target=%s" % (rec["gland_uy_min"], rec["target_mm"]))
    if rec["bc_mm"] != rec["target_mm"]: reasons.append("bc mismatch")
    if not os.path.exists(rst): reasons.append("rst missing")
    rec["valid"] = len(reasons) == 0
    rec["invalid_reason"] = reasons
    records.append(rec)

with open(os.path.join(OUT, "three_ring.json"), "w", encoding="utf-8") as f:
    json.dump(records, f, indent=1, ensure_ascii=False)

cols = ["tag", "target_mm", "bc_mm", "gland_uy_min", "gland_FY", "rear_FY",
        "balance_diff_N", "n_error", "converged", "max_substep", "valid"]
rows = []
for r in records:
    row = {c: r.get(c) for c in cols}
    for k, label, kind in PAIRS:
        p = r["pairs"][label]
        row[label+"_nclosed"] = p["n_closed"]
        row[label+"_pmax"] = p["pmax"]
        row[label+"_pmean"] = p["pmean_closed"]
        row[label+"_pweighted"] = p["pweighted_closed"]
        row[label+"_z"] = "%s..%s" % (p["closed_z"][0], p["closed_z"][1])
        row[label+"_r"] = "%s..%s" % (p["closed_r"][0], p["closed_r"][1])
    rows.append(row)
allcols = cols + [label+"_"+s for _,label,_ in PAIRS for s in
                  ("nclosed","pmax","pmean","pweighted","z","r")]
with open(os.path.join(OUT, "three_ring.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(allcols)
    for r in rows:
        w.writerow([r.get(c) for c in allcols])

for r in records:
    print("\n%s tgt=%.3f uy=%s Fg=%s Fr=%s diff=%s valid=%s %s" % (
        r["tag"], r["target_mm"], r["gland_uy_min"], r["gland_FY"], r["rear_FY"],
        r["balance_diff_N"], r["valid"], r["invalid_reason"]))
    for k, label, kind in PAIRS:
        p = r["pairs"][label]
        print("  %-28s n=%2d closed=%2d pmax=%s mean=%s wavg=%s z=%s r=%s" % (
            label, p["n_elem"], p["n_closed"], p["pmax"], p["pmean_closed"],
            p["pweighted_closed"], p["closed_z"], p["closed_r"]))
print("\nparse done")
