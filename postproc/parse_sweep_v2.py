# -*- coding: ascii -*-
# Parse v55 sweep v2 diagnostic cases. Read-only over existing outputs.
# Validity: zero errors, converged, rst gland UY matches target within 1e-3 mm.
import os, re, json, csv

OUT = r".\runs\verify\sweep_v2"
TAGS = ["D050", "D055", "D060", "D070", "D080", "D100", "D120"]

def fnum(s):
    try: return float(s)
    except: return None

records = []
for tag in TAGS:
    inp = os.path.join(OUT, "sw_%s.inp" % tag)
    out = os.path.join(OUT, "sw_%s.out" % tag.lower())
    rst = os.path.join(OUT, "sw_%s.rst" % tag.lower())
    rec = {"tag": tag}

    it = open(inp, encoding="utf-8", errors="replace").read()
    mt = re.search(r"disp=(-?[0-9.]+)", it)
    rec["target_mm"] = fnum(mt.group(1)) if mt else None
    gl = [ln for ln in it.splitlines() if "cm,N_glnd,node" in ln]
    mb = re.search(r"d,all,uy,(-?[0-9.]+)", gl[0]) if gl else None
    rec["bc_mm"] = fnum(mb.group(1)) if mb else None

    glp = open(os.path.join(OUT, "%s_glnd.txt" % tag)).read().split()
    rec["gland_uy_max"] = fnum(glp[0]); rec["gland_uy_min"] = fnum(glp[1])
    rgp = open(os.path.join(OUT, "%s_ring.txt" % tag)).read().split()
    rec["ring_uy_min"] = fnum(rgp[0]); rec["ring_uy_max"] = fnum(rgp[1])
    rec["ring_ux_min"] = fnum(rgp[2]); rec["ring_ux_max"] = fnum(rgp[3])

    ot = open(out, encoding="utf-8", errors="replace").read().splitlines()
    me = [l for l in ot if "NUMBER OF ERROR" in l]
    rec["n_error"] = int(re.search(r"=\s*(\d+)", me[0]).group(1)) if me else None
    rec["converged"] = (any("SOLUTION CONVERGED AFTER" in l for l in ot)
                        and not any("SOLUTION NOT CONVERGED" in l or "DOES NOT CONVERGE" in l for l in ot))
    subs = [int(m.group(1)) for l in ot
            for m in [re.match(r".*SUBSTEP\s+(\d+)\s+COMPLETED", l)] if m]
    rec["max_substep"] = max(subs) if subs else None
    ci = [l for l in ot if "SET COMMAND GOT LOAD STEP" in l]
    rec["post1_set"] = ci[0].strip() if ci else None

    vals = [l for l in ot if re.match(r"\s*VALUE\s", l)]
    rec["gland_FY"] = fnum(vals[0].split()[-1]) if len(vals) > 0 else None
    rec["rear_FY"] = fnum(vals[1].split()[-1]) if len(vals) > 1 else None

    # section slices
    i_el = next((i for i, l in enumerate(ot) if "LIST ALL SELECTED ELEMENTS" in l), None)
    i_nl = next((i for i, l in enumerate(ot) if "LIST ALL SELECTED NODES" in l), None)
    i_sum = next((i for i, l in enumerate(ot) if "SUM ALL THE ACTIVE ENTRIES" in l), None)

    elem_nodes = {}
    if i_el is not None:
        end = i_nl if i_nl else i_el + 60
        for l in ot[i_el:end]:
            tok = l.split()
            if (len(tok) >= 9 and tok[0].isdigit()
                    and tok[-3].isdigit() and tok[-2].isdigit() and tok[-1].isdigit()):
                elem_nodes[int(tok[0])] = [int(tok[-3]), int(tok[-2]), int(tok[-1])]

    nodes = {}
    if i_nl is not None:
        end = i_sum if i_sum else i_nl + 600
        for l in ot[i_nl:end]:
            m = re.match(r"\s*(\d+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)\s+[-0-9.E+]+", l)
            if m:
                nodes[int(m.group(1))] = (fnum(m.group(2)), fnum(m.group(3)))

    closed, allp = [], []
    i_tab = next((i for i, l in enumerate(ot) if "PRINT ELEMENT TABLE ITEMS PER ELEMENT" in l), None)
    if i_tab is not None:
        for l in ot[i_tab:]:
            m = re.match(r"\s*(\d+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)", l)
            if m:
                e = int(m.group(1)); prs = fnum(m.group(2)); st = fnum(m.group(3))
                allp.append((e, prs, st))
                if prs is not None and prs > 1e-6:
                    closed.append((e, prs, st))
            elif re.match(r"\s*MINIMUM VALUES", l):
                break

    rec["n_contact_elems"] = len(allp)
    rec["n_closed"] = len(closed)
    closed_r = []
    for e, prs, st in closed:
        ns = elem_nodes.get(e, [])
        xs = [nodes[n][0] for n in ns if n in nodes]
        r = sum(xs) / len(xs) if xs else None
        closed_r.append((e, prs, st, r))
    if closed_r:
        rs = [x[3] for x in closed_r if x[3] is not None]
        rec["closed_r_min"] = min(rs); rec["closed_r_max"] = max(rs)
        rec["pmax_closed"] = max(x[1] for x in closed_r)
        rec["pavg_closed"] = sum(x[1] for x in closed_r) / len(closed_r)
        rec["n_closed_apex"] = sum(1 for x in closed_r if x[3] is not None and abs(x[3] - 13.50) <= 0.35)
        rec["n_closed_left"] = sum(1 for x in closed_r if x[3] is not None and x[3] < 13.15)
        rec["n_closed_right"] = sum(1 for x in closed_r if x[3] is not None and x[3] > 13.85)
    else:
        rec["closed_r_min"] = rec["closed_r_max"] = None
        rec["pmax_closed"] = 0.0; rec["pavg_closed"] = 0.0
        rec["n_closed_apex"] = rec["n_closed_left"] = rec["n_closed_right"] = 0

    ms = re.search(r"PRS\s+([-0-9.E+]+)", "\n".join(ot))
    rec["prs_sum"] = fnum(ms.group(1)) if ms else None

    uy_act = rec["gland_uy_min"]
    reasons = []
    if rec["n_error"] != 0: reasons.append("error=%s" % rec["n_error"])
    if not rec["converged"]: reasons.append("not converged")
    if uy_act is not None and abs(uy_act - rec["target_mm"]) > 1e-3:
        reasons.append("uy_act=%s target=%s" % (uy_act, rec["target_mm"]))
    if rec["bc_mm"] != rec["target_mm"]: reasons.append("bc mismatch")
    if not os.path.exists(rst): reasons.append("rst missing")
    rec["valid"] = len(reasons) == 0
    rec["invalid_reason"] = reasons
    records.append(rec)

with open(os.path.join(OUT, "sweep_v2.json"), "w", encoding="utf-8") as f:
    json.dump(records, f, indent=1, ensure_ascii=False)

cols = ["tag", "target_mm", "bc_mm", "gland_uy_min", "gland_FY", "rear_FY",
        "n_closed", "closed_r_min", "closed_r_max", "n_closed_apex",
        "n_closed_left", "n_closed_right", "pmax_closed", "pavg_closed",
        "prs_sum", "ring_uy_min", "ring_ux_max", "max_substep", "valid", "invalid_reason"]
with open(os.path.join(OUT, "sweep_v2.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(cols)
    for r in records:
        w.writerow([r.get(c) for c in cols])

for r in records:
    print("%s tgt=%.3f bc=%.4f uy=%s F=%s closed=%d r[%s,%s] apex/L/R=%d/%d/%d pmax=%.2f valid=%s %s" % (
        r["tag"], r["target_mm"], r["bc_mm"], r["gland_uy_min"], r["gland_FY"],
        r["n_closed"], r["closed_r_min"], r["closed_r_max"],
        r["n_closed_apex"], r["n_closed_left"], r["n_closed_right"],
        r["pmax_closed"], r["valid"], r["invalid_reason"]))
print("parse done")
