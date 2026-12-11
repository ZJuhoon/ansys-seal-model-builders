# -*- coding: utf-8 -*-
# Parse stress/deformation extraction from ex_D100/D120.out (read-only over existing rst post1).
import os, re, json, csv, statistics

OUT = r".\runs\verify\stress_v2"
TAGS = ["D100", "D120"]
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:E[-+]?\d+)?"
BAD = ("NODE", "STAT", "CURRENT", "ELEMENT", "MAPDL", "TITLE=", "LOAD STEP", "TIME/FREQ",
       "THE FOLLOWING", "DSYS", "POST1", "ELEM", "MINIMUM", "MAXIMUM", "VALUE", "STORE",
       "OPENED", "COMMAND", "PRINT", "SELECT", "SUMMARY")

def nums(s):
    return [float(x) for x in re.findall(NUM, s)]

def row(line, ncol):
    if any(b in line for b in BAD): return None
    m = re.match(r"^\s*(\d{1,6})\s+(.+)$", line)
    if not m: return None
    t = nums(m.group(2))
    if len(t) < ncol: return None
    return int(m.group(1)), t

records = []
for tag in TAGS:
    out = os.path.join(OUT, f"ex_{tag}.out")
    lines = open(out, encoding="utf-8", errors="replace").read().splitlines()

    nl = [i for i, l in enumerate(lines) if "LIST ALL SELECTED NODES" in l]
    pe = [i for i, l in enumerate(lines) if "PRINT ELEMENT TABLE" in l]

    def parse_nlist(a, b):
        m = {}
        for l in lines[a:b]:
            r = row(l, 2)
            if r: m[r[0]] = (r[1][0], r[1][1])
        return m
    contact_nodes = parse_nlist(nl[0] + 1, nl[1])
    rear_nodes = parse_nlist(nl[1] + 1, pe[0])

    ring_rows = []
    for l in lines[pe[0]:pe[1] if len(pe) > 1 else len(lines)]:
        if "MINIMUM VALUES" in l: break
        r = row(l, 8)
        if r:
            t = r[1]
            ring_rows.append({"elem": r[0], "seqv": t[0], "s1": t[1], "s2": t[2], "s3": t[3],
                              "epe": t[4], "ept": t[5], "xc": t[6], "yc": t[7]})

    pu = next(i for i, l in enumerate(lines) if "PRINT U" in l)
    u_end = pe[1] if len(pe) > 1 else len(lines)
    nodes_u = {}
    for l in lines[pu:u_end]:
        r = row(l, 2)
        if r: nodes_u[r[0]] = {"ux": r[1][0], "uy": r[1][1]}

    contact_rows = []
    for l in lines[pe[-1]:]:
        if "MINIMUM VALUES" in l: break
        r = row(l, 3)
        if r: contact_rows.append({"elem": r[0], "prs": r[1][0], "st": r[1][1], "xc": r[1][2]})

    rec = {"tag": tag, "n_ring_elem": len(ring_rows), "n_contact_elem": len(contact_rows),
           "n_contact_nodes": len(contact_nodes), "n_rear_nodes": len(rear_nodes),
           "n_nodes_u": len(nodes_u)}

    if ring_rows:
        seqv = [r["seqv"] for r in ring_rows]
        imax = max(range(len(ring_rows)), key=lambda i: ring_rows[i]["seqv"])
        rmax = ring_rows[imax]
        rec.update({
            "seqv_max": max(seqv), "seqv_mean": statistics.mean(seqv),
            "s1_max": max(r["s1"] for r in ring_rows),
            "s3_min": min(r["s3"] for r in ring_rows),
            "epe_eqv_max": max(r["epe"] for r in ring_rows),
            "ept_eqv_max": max(r["ept"] for r in ring_rows),
            "seqv_max_loc": {"xc": rmax["xc"], "yc": rmax["yc"], "elem": rmax["elem"]},
        })

    uy_c = [nodes_u[n]["uy"] for n in contact_nodes if n in nodes_u]
    uy_r = [nodes_u[n]["uy"] for n in rear_nodes if n in nodes_u]
    ux_all = [v["ux"] for v in nodes_u.values()]
    uy_all = [v["uy"] for v in nodes_u.values()]
    mean_c = statistics.mean(uy_c) if uy_c else None
    mean_r = statistics.mean(uy_r) if uy_r else None
    h = 5.0
    comp = (mean_c - mean_r) if mean_c is not None and mean_r is not None else None
    rec.update({
        "node_uy_min": min(uy_all) if uy_all else None,
        "node_uy_max": max(uy_all) if uy_all else None,
        "node_ux_min": min(ux_all) if ux_all else None,
        "node_ux_max": max(ux_all) if ux_all else None,
        "contact_uy_mean": mean_c, "rear_uy_mean": mean_r,
        "ring_compression_mm": (-comp) if comp is not None else None,
        "ring_axial_strain": (-comp) / h if comp is not None else None,
        "h_mm": h,
        "contact_uy_min": min(uy_c) if uy_c else None,
    })

    closed = [r for r in contact_rows if r["prs"] > 1e-6]
    rec.update({
        "n_closed": len(closed),
        "prs_max": max((r["prs"] for r in contact_rows), default=0.0),
        "prs_avg_closed": statistics.mean([r["prs"] for r in closed]) if closed else 0.0,
        "closed_r_min": min((r["xc"] for r in closed), default=None),
        "closed_r_max": max((r["xc"] for r in closed), default=None),
    })
    rec["yield_assumption_MPa"] = 25.0
    rec["seqv_ratio_to_yield"] = (rec.get("seqv_max") or 0) / 25.0
    rec["above_assumed_yield"] = bool((rec.get("seqv_max") or 0) > 25.0)
    records.append(rec)
    print(tag, "elem=%d nodes_u=%d closed=%d seqv_max=%.3f mean=%.3f comp=%.5f strain=%.4f pmax=%.2f rearUy=%.5f" % (
        rec["n_ring_elem"], rec["n_nodes_u"], rec["n_closed"], rec["seqv_max"], rec["seqv_mean"],
        rec["ring_compression_mm"], rec["ring_axial_strain"], rec["prs_max"], rec["rear_uy_mean"]))

with open(os.path.join(OUT, "stress_v2.json"), "w", encoding="utf-8") as f:
    json.dump(records, f, indent=1, ensure_ascii=False)

cols = ["tag", "n_ring_elem", "seqv_max", "seqv_mean", "s1_max", "s3_min",
        "epe_eqv_max", "ept_eqv_max", "contact_uy_mean", "rear_uy_mean",
        "ring_compression_mm", "ring_axial_strain", "contact_uy_min",
        "node_ux_min", "node_ux_max", "n_closed", "prs_max", "prs_avg_closed",
        "closed_r_min", "closed_r_max", "seqv_ratio_to_yield", "above_assumed_yield"]
with open(os.path.join(OUT, "stress_v2.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(cols)
    for r in records:
        w.writerow([r.get(c) for c in cols])
print("parse done")
