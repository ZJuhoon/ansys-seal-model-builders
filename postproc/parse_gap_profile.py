import re, os, math, json, statistics
post = r".\\post1"
pat = re.compile(r"^\s*(\d+)\s+([+-]?(?:\d+\.\d+E[+-]?\d+|\d+\.\d+))\s+([+-]?(?:\d+\.\d+E[+-]?\d+|\d+\.\d+))\s+([+-]?(?:\d+\.\d+E[+-]?\d+|\d+\.\d+))")

def load(k):
    d={}
    with open(os.path.join(post,f"g{k}.txt"),errors="replace") as f:
        for line in f:
            m=pat.match(line)
            if m:
                d[int(m.group(1))]=[float(m.group(2))*1000,float(m.group(3))*1000,float(m.group(4))*1000]
    return d

ring=set()
with open(os.path.join(post,"bodyk10.txt"),errors="replace") as f:
    for line in f:
        m=pat.match(line)
        if m: ring.add(int(m.group(1)))

def fit(pts):
    n=len(pts)
    if n<2: return None
    sr=sum(p[0] for p in pts); sz=sum(p[1] for p in pts)
    srr=sum(p[0]**2 for p in pts); srz=sum(p[0]*p[1] for p in pts)
    dd=n*srr-sr*sr
    if abs(dd)<1e-12: return None
    a=(n*srz-sr*sz)/dd; b=(sz-a*sr)/n
    # residual / R2
    zbar=sz/n
    sst=sum((p[1]-zbar)**2 for p in pts)
    sse=sum((p[1]-(a*p[0]+b))**2 for p in pts)
    r2=1-sse/sst if sst>1e-12 else 1.0
    return a,b,n,r2,math.sqrt(sse/n)

def analyze(ks, tag):
    raw={}
    for k in ks: raw.update(load(k))
    gland=[]; ringp=[]
    for nid,(x,y,z) in raw.items():
        r=math.hypot(x,y)
        (ringp if nid in ring else gland).append((r,z,nid,x,y))
    res={"gland_nodes":len(gland),"ring_nodes":len(ringp),
         "gland_r":[round(min(p[0] for p in gland),3),round(max(p[0] for p in gland),3)],
         "ring_r":[round(min(p[0] for p in ringp),3),round(max(p[0] for p in ringp),3)]}
    bands={}
    for band,lo,hi in [("inner",11.0,13.5),("outer",13.5,16.1)]:
        g=[(p[0],p[1]) for p in gland if lo<=p[0]<=hi]
        t=[(p[0],p[1]) for p in ringp if lo<=p[0]<=hi]
        fg=fit(g); ft=fit(t)
        rm=(lo+hi)/2
        zg=fg[0]*rm+fg[1]; zt=ft[0]*rm+ft[1]; dz=zt-zg
        cos=1/math.sqrt(1+fg[0]**2)
        gn=dz*cos   # 法向间隙 = 轴向间距 * cos(倾角) = dz/sqrt(1+a^2)
        bands[band]={"gland_n":len(g),"ring_n":len(t),
            "gland_line":[round(fg[0],4),round(fg[1],4)],"gland_R2":round(fg[3],5),"gland_rms_mm":round(fg[4],4),
            "ring_line":[round(ft[0],4),round(ft[1],4)],"ring_R2":round(ft[3],5),"ring_rms_mm":round(ft[4],4),
            "r_mid":rm,"z_gland":round(zg,4),"z_ring":round(zt,4),
            "dz_axial_mm":round(dz,4),                 # 正确：轴向闭合行程 = |dz|
            "normal_gap_mm":round(gn,4),               # 法向间隙 = |dz|/sqrt(1+a^2)
            "cos":round(cos,4)}
    res["bands"]=bands
    # 全径向 0.25 mm 分箱
    bins={}
    lo0,hi0=11.0,16.0
    edges=[lo0+i*0.25 for i in range(int((hi0-lo0)/0.25)+1)]
    for i in range(len(edges)-1):
        a0,b0=edges[i],edges[i+1]
        gz=[p[1] for p in gland if a0<=p[0]<b0]
        tz=[p[1] for p in ringp if a0<=p[0]<b0]
        if gz and tz:
            dz=statistics.mean(tz)-statistics.mean(gz)
            bins[f"{a0:.2f}-{b0:.2f}"]={"n_g":len(gz),"n_r":len(tz),
                "z_g":round(statistics.mean(gz),4),"z_r":round(statistics.mean(tz),4),
                "dz_axial_mm":round(dz,4)}
    res["profile_bins"]=bins
    dzs=[(v["dz_axial_mm"],k) for k,v in bins.items()]
    res["min_axial_dz_bin"]={"bin":min(dzs)[1],"dz_mm":min(dzs)[0]}
    res["max_axial_dz_bin"]={"bin":max(dzs)[1],"dz_mm":max(dzs)[0]}
    # V 转折带 13.25-13.75 节点级（按拟合线在各节点 r 处比较）
    apex=[]
    for band in ("inner","outer"):
        b=bands[band]
        ga,gb=b["gland_line"]; ta,tb=b["ring_line"]
        for p in gland+ringp:
            r=p[0]
            if 13.25<=r<=13.75:
                dz=(ta*r+tb)-(ga*r+gb)
                apex.append((abs(dz),round(r,3),round(dz,4)))
    apex.sort()
    res["apex_13.25_13.75"]={"n":len(apex),"min_abs_axial_dz_mm":round(apex[0][0],4),
        "at_r":apex[0][1],"dz":apex[0][2],"max_abs":round(apex[-1][0],4)}
    return res

out={}
out["2359_N"]=analyze([29,30],"N")
out["2917_P"]=analyze([33,34],"P")

# 求解器 GAP 交叉核对（节点级，m -> mm）
def load_contact(k):
    d={}
    with open(os.path.join(post,f"c{k}.txt"),errors="replace") as f:
        cur=None
        for line in f:
            parts=line.split()
            if len(parts)>=8 and re.match(r"^\d+$",parts[0]):
                try:
                    nid=int(parts[0]); stat=float(parts[1]); gap=float(parts[7])*1000
                    d[nid]=(stat,gap)
                except: pass
    return d
for tag,ks in [("2359_N",[29,30]),("2917_P",[33,34])]:
    cc={}
    for k in ks: cc.update(load_contact(k))
    gaps=[g for _,g in cc.values()]
    out[tag]["solver_gap_mm"]={"nodes":len(cc),"min_open_mm":round(min(gaps),4),
        "max_open_mm":round(max(gaps),4),"stat_open":sum(1 for s,_ in cc.values() if s==1)}

json.dump(out,open(os.path.join(post,"flank_gap_fix.json"),"w"),indent=1,ensure_ascii=False)
print(json.dumps(out,indent=1,ensure_ascii=False))
