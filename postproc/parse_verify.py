# -*- coding: ascii -*-
import os, re, json, glob

VERIFY = r".\runs\verify"
TAGS = [("-04", -0.04), ("-05", -0.05), ("-06", -0.06), ("-08", -0.08)]

def fnum(s):
    try:
        return float(s)
    except Exception:
        return None

results = []
for tag, disp in TAGS:
    p = os.path.join(VERIFY, "rcase_%s.out" % tag)
    lines = open(p, errors="replace").read().splitlines()
    # reaction VALUE lines: first gland, second rear
    vals = [l for l in lines if re.match(r"\s*VALUE\s", l)]
    def fy(line):
        t = line.split()
        return fnum(t[-1]) if len(t) >= 3 else None
    gland_fy = fy(vals[0]) if vals else None
    rear_fy = fy(vals[1]) if len(vals) > 1 else None
    # SSUM PRS total
    prs_sum = None
    for l in lines:
        m = re.match(r"\s*PRS\s+([-0-9.E+]+)", l)
        if m:
            prs_sum = float(m.group(1)); break
    # pretab rows
    rows = []
    in_tab = False
    for l in lines:
        if "POST1 ELEMENT TABLE LISTING" in l:
            in_tab = True; continue
        if in_tab:
            m = re.match(r"\s*(\d+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)", l)
            if m:
                rows.append(dict(elem=int(m.group(1)), prs=float(m.group(2)),
                                 st=float(m.group(3)), gap=float(m.group(4))))
            elif re.match(r"\s*MINIMUM VALUES", l):
                break
    nce = len(rows)
    closed = [r for r in rows if r["prs"] > 1e-6]
    prmax = max((r["prs"] for r in rows), default=0.0)
    prs_closed_sum = sum(r["prs"] for r in closed)
    avg_all = prs_sum / nce if prs_sum is not None and nce else 0.0
    avg_closed = prs_closed_sum / len(closed) if closed else 0.0
    # element -> approx radius: 664..679 left r 11->13.5, 680..695 right 13.5->16
    def approx_r(e):
        if e <= 679:
            i = e - 664
            return 11.0 + (13.5 - 11.0) * (i + 0.5) / 16.0
        j = e - 680
        return 13.5 + (16.0 - 13.5) * (j + 0.5) / 16.0
    closed_r = [(r["elem"], round(approx_r(r["elem"]), 2), round(r["prs"], 2), r["st"]) for r in closed]
    # deformation txt
    def read_txt(name):
        fp = os.path.join(VERIFY, "%s_%s.txt" % (name, tag))
        if not os.path.exists(fp): return None
        v = open(fp).read().split()
        return [fnum(x) for x in v if re.match(r"[-0-9.E+]", x)]
    rdef = read_txt("rdef")
    rglnd = read_txt("rglnd")
    # convergence / errors
    nerr = sum(1 for l in lines if "NUMBER OF ERROR" in l)
    err_line = [l for l in lines if re.match(r"\s*NUMBER OF ERROR", l)]
    nerr_n = 0
    if err_line:
        m = re.search(r"=\s*(\d+)", err_line[-1]); nerr_n = int(m.group(1)) if m else 0
    nsub = len([l for l in lines if "SUBSTEP" in l and "COMPLETED" in l])
    results.append(dict(tag=tag, disp_mm=disp, gland_fy_N=gland_fy, rear_fy_N=rear_fy,
                        nce=nce, n_closed=len(closed), prmax_MPa=prmax,
                        prs_sum=prs_sum, avg_all_MPa=avg_all, avg_closed_MPa=avg_closed,
                        closed=closed_r, rdef=rdef, rglnd=rglnd,
                        n_substep=nsub, n_error=nerr_n))

for r in results:
    print(json.dumps(r, ensure_ascii=False))

with open(os.path.join(VERIFY, "reduced_summary.json"), "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print("wrote reduced_summary.json")
