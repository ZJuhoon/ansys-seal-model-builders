# -*- coding: utf-8 -*-
import os, re, json, csv

SENS = r".\runs\verify\mesh_sens"
SW = r".\runs\verify\sweep_v2"
TAGS = [("M035", 0.35), ("M018", 0.18)]

def fnum(s):
    try: return float(s)
    except: return None

records = []
for tag, esize in TAGS:
    out = os.path.join(SENS, f"sw_{tag.lower()}.out")
    ot = open(out, encoding="utf-8", errors="replace").read().splitlines()
    rec = {"tag": tag, "esize": esize}

    me = [l for l in ot if "NUMBER OF ERROR" in l]
    rec["n_error"] = int(re.search(r"=\s*(\d+)", me[0]).group(1)) if me else None
    rec["converged"] = any("SOLUTION CONVERGED AFTER" in l for l in ot)
    subs = [int(m.group(1)) for l in ot
            for m in [re.match(r".*SUBSTEP\s+(\d+)\s+COMPLETED", l)] if m]
    rec["max_substep"] = max(subs) if subs else None

    vals = [l for l in ot if re.match(r"\s*VALUE\s", l)]
    rec["gland_FY"] = fnum(vals[0].split()[-1]) if vals else None
    rec["rear_FY"] = fnum(vals[1].split()[-1]) if len(vals) > 1 else None

    m1 = re.search(r"AREA\s+1 MESHED WITH\s+(\d+) QUADRILATERALS,\s*(\d+)", "\n".join(ot))
    rec["ring_elem"] = (int(m1.group(1)) + int(m1.group(2))) if m1 else None

    i_el = next((i for i, l in enumerate(ot) if "LIST ALL SELECTED ELEMENTS" in l), None)
    i_nl = next((i for i, l in enumerate(ot) if "LIST ALL SELECTED NODES" in l), None)
    elem_nodes = {}
    if i_el is not None:
        end = i_nl if i_nl else i_el + 200
        for l in ot[i_el:end]:
            tok = l.split()
            if len(tok) >= 9 and tok[0].isdigit() and tok[-3].isdigit() and tok[-2].isdigit() and tok[-1].isdigit():
                elem_nodes[int(tok[0])] = [int(tok[-3]), int(tok[-2]), int(tok[-1])]
    nodes = {}
    if i_nl is not None:
        for l in ot[i_nl:]:
            m = re.match(r"\s*(\d+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)\s+[-0-9.E+]+", l)
            if m: nodes[int(m.group(1))] = (fnum(m.group(2)), fnum(m.group(3)))
            elif "POST1 ELEMENT TABLE" in l: break

    closed, allp = [], []
    i_tab = next((i for i, l in enumerate(ot) if "PRINT ELEMENT TABLE ITEMS PER ELEMENT" in l), None)
    if i_tab is not None:
        for l in ot[i_tab:]:
            m = re.match(r"\s*(\d+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)", l)
            if m:
                e, prs, st = int(m.group(1)), fnum(m.group(2)), fnum(m.group(3))
                allp.append((e, prs, st))
                if prs is not None and prs > 1e-6: closed.append((e, prs, st))
            elif re.match(r"\s*MINIMUM VALUES", l):
                # continue across pages; only stop at second MINIMUM after contact rows
                pass
    closed_r = []
    for e, prs, st in closed:
        ns = elem_nodes.get(e, [])
        xs = [nodes[n][0] for n in ns if n in nodes]
        r = sum(xs)/len(xs) if xs else None
        closed_r.append((e, prs, st, r))
    rec["n_contact_elems"] = len(allp)
    rec["n_closed"] = len(closed)
    rec["pmax"] = max(x[1] for x in closed_r) if closed_r else 0.0
    rec["pavg"] = sum(x[1] for x in closed_r)/len(closed_r) if closed_r else 0.0
    rr = [x[3] for x in closed_r if x[3] is not None]
    rec["r_min"] = min(rr) if rr else None
    rec["r_max"] = max(rr) if rr else None
    records.append(rec)

# baseline from sweep_v2.json
sw = {r["tag"]: r for r in json.load(open(os.path.join(SW, "sweep_v2.json"), encoding="utf-8"))}
b = sw["D120"]
baseline = {"tag": "BASE", "esize": 0.25, "ring_elem": None,
            "gland_FY": b["gland_FY"], "rear_FY": b["rear_FY"],
            "n_closed": b["n_closed"], "pmax": b["pmax_closed"], "pavg": b["pavg_closed"],
            "r_min": b["closed_r_min"], "r_max": b["closed_r_max"], "n_error": 0,
            "converged": True, "max_substep": b["max_substep"]}

allrec = [baseline] + records
for r in allrec:
    F = abs(r["gland_FY"]) if r["gland_FY"] is not None else None
    r["F_abs"] = F
    if F is not None and baseline["gland_FY"] is not None:
        r["F_dev_pct"] = 100*(F - abs(baseline["gland_FY"]))/abs(baseline["gland_FY"])
    if r["pmax"]:
        r["pmax_dev_pct"] = 100*(r["pmax"] - baseline["pmax"])/baseline["pmax"]

with open(os.path.join(SENS, "mesh_sens.json"), "w", encoding="utf-8") as f:
    json.dump(allrec, f, indent=1, ensure_ascii=False)

cols = ["tag", "esize", "ring_elem", "gland_FY", "F_abs", "F_dev_pct", "n_closed",
        "pmax", "pmax_dev_pct", "pavg", "r_min", "r_max", "max_substep", "converged"]
with open(os.path.join(SENS, "mesh_sens.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(cols)
    for r in allrec: w.writerow([r.get(c) for c in cols])

for r in allrec:
    print("%s esize=%.2f F=%8.2F closed=%2d pmax=%6.2f pavg=%5.2f devF=%+.1f%%" % (
        r["tag"], r["esize"], r["F_abs"] or 0, r["n_closed"], r["pmax"], r["pavg"],
        r.get("F_dev_pct") or 0))
print("parse done")
