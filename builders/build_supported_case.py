# -*- coding: utf-8 -*-
"""Generate the 12 MPa axisymmetric seal contact baseline from the seal-core STEP meridian.

Revision 2 (2026-12-08):
- Gland axial: two-step preload. LS1 displaces gland top into position, LS2 deletes the
  temporary axial DOF and applies the equivalent disc-spring face pressure; the gland
  then rides the packing under force balance instead of being locked by UY=0.
- Three load steps: LS1 seating displacement, LS2 spring force release, LS3 inlet pressure.
- FPP seeded on every wetted seal interface along the likely communication path.
- CLI: --preload-stroke, --interference-um, --inlet {inner,both,backface}.

Units: N-mm-MPa.
"""
import argparse
import math
from pathlib import Path


class Deck:
    def __init__(self, job, mesh, fkn, pinball=0.0, fpp_ke14=3, mat_level="linear", alag=0):
        self.lines = [f"/FILNAME,{job}", "/TITLE,Three V-packings with CAD lower support", "/PREP7"]
        self.next_keypoint = 1
        self.next_line = 1
        self.next_area = 1
        self.add("ET,1,PLANE183", "KEYOPT,1,3,1", "ET,2,TARGE169", "KEYOPT,2,10,1",
                 "ET,3,CONTA172", f"KEYOPT,3,2,{2 if alag else 0}", "KEYOPT,3,4,0", f"KEYOPT,3,14,{fpp_ke14}",
                 "ET,4,SURF153", "KEYOPT,4,3,1", "R,90", "R,91")
        # density in t/mm3 for N-mm-MPa-t unit system: kg/m3 * 1e-9.
        # model: none=linear elastic; miso=temporary estimated MISO;
        # biso=proxy 25% carbon/graphite-filled PTFE dual-linear (BISO).
        levels = {
            "linear": dict(e=700, nu=.42, d=2.1e-9, model="none"),
            "low":    dict(e=400, nu=.42, d=2.1e-9, model="miso", sy=7.0),
            "mid":    dict(e=500, nu=.42, d=2.1e-9, model="miso", sy=11.7),
            "high":   dict(e=600, nu=.42, d=2.1e-9, model="miso", sy=17.0),
            # Proxy card: vendor 25% C/Gr-filled PTFE room-temp anchors
            # fitted to dual-linear isotropic hardening; 40C working proxy only.
            # sigma_y=10.683 MPa, plastic tangent Et=235.12 MPa. Anchors cover to
            # ~5% nominal compressive strain; beyond that is extrapolation.
            "biso":   dict(e=700, nu=.42, d=2.1e-9, model="biso", sy=10.683, et=235.12),
        }
        L = levels[mat_level]
        e1, nu1, d1 = L["e"], L["nu"], L["d"]
        self.add(f"MP,EX,1,{e1}", f"MP,PRXY,1,{nu1}", f"MP,DENS,1,{d1:g}")
        self.add("MP,EX,2,215000", "MP,PRXY,2,.30", "MP,DENS,2,7.7e-9")
        self.add("MP,EX,4,206000", "MP,PRXY,4,.30", "MP,DENS,4,7.85e-9")
        if L["model"] == "miso":
            sy = L["sy"]
            ey = sy / e1
            et = 0.15 * e1
            epl1, epl2 = 0.03 - ey, 0.06 - ey
            s1 = sy + et * epl1
            s2 = sy + et * epl2
            self.add("! TEMPORARY estimated MISO filled-PTFE curve, NOT tested; sensitivity only")
            self.add("TB,PLAS,1,,,MISO")
            self.add(f"TBPT,,0,{sy:.4f}")
            self.add(f"TBPT,,{epl1:.6f},{s1:.4f}")
            self.add(f"TBPT,,{epl2:.6f},{s2:.4f}")
        elif L["model"] == "biso":
            self.add("! PROXY 25% C/Gr-filled PTFE BISO dual-linear; fitted from room-temp public anchors, NOT tested; 40C proxy")
            self.add("TB,PLAS,1,1,,BISO")
            self.add(f"TBDATA,1,{L['sy']:.4f},{L['et']:.4f}")
        self.add("MP,MU,3,0.18", f"ESIZE,{mesh:g}", "MSHKEY,0")
        self.fkn = fkn
        self.pinball = pinball

    def add(self, *lines):
        self.lines.extend(lines)

    def polygon(self, name, points, labels, material, sizes=None):
        self.add(f"! {name}")
        keys = list(range(self.next_keypoint, self.next_keypoint + len(points)))
        self.next_keypoint += len(points)
        for key, (r, z) in zip(keys, points):
            self.add(f"K,{key},{r:.8f},{z:.8f}")
        edges = {}
        for key, following, label in zip(keys, keys[1:] + keys[:1], labels):
            self.add(f"L,{key},{following}")
            edges[label] = self.next_line
            self.next_line += 1
        self.add("AL," + ",".join(map(str, edges.values())))
        self.add(f"ASEL,S,AREA,,{self.next_area}", f"AATT,{material},,1", "ALLSEL,ALL")
        self.next_area += 1
        for label, size in (sizes or {}).items():
            self.add(f"LESIZE,{edges[label]},{size:g}")
        return edges

    def select_line_nodes(self, line):
        self.add("ALLSEL,ALL", f"LSEL,S,LINE,,{line}", "NSLL,S,1")

    def overlay(self, line, element_type, real, material):
        self.select_line_nodes(line)
        self.add("ESEL,S,TYPE,,1", f"TYPE,{element_type}", f"REAL,{real}", f"MAT,{material}", "ESURF", "ALLSEL,ALL")

    def pair(self, real, contact, target, name):
        # CONTA172 real const: 3=FKN, 4=FTOLN, 6=PINB, 12=FKT, 27=PPCN, 28=FPAT.
        lines = [f"! REAL {real}: {name}",
                 f"R,{real},,,{self.fkn:g},-0.0015",
                 f"RMODIF,{real},28,0.02"]
        if self.pinball > 0:
            lines.append(f"RMODIF,{real},6,{self.pinball:g}")
        self.add(*lines)
        self.overlay(target, 2, real, 4)
        self.overlay(contact, 3, real, 3)

    def constrain(self, line, component, radial=False, axial=False):
        self.select_line_nodes(line)
        self.add(f"CM,{component},NODE")
        if radial:
            self.add("D,ALL,UX,0")
        if axial:
            self.add("D,ALL,UY,0")
        self.add("ALLSEL,ALL")

    def make_node_component(self, line, component):
        self.select_line_nodes(line)
        self.add(f"CM,{component},NODE", "ALLSEL,ALL")


def packing(deck, number, bottom, bore, mesh, r1_root=0.0, r3_root=0.0):
    slope = 0.8
    end_shift = slope * (bore - 11.0)
    points = [(bore, bottom + end_shift), (13.5, bottom + 2), (16, bottom),
              (16, bottom + 5), (13.5, bottom + 7), (bore, bottom + 5 + end_shift)]
    labels = ["low_i", "low_o", "outer", "high_o", "high_i", "inner"]
    if number == 1:
        points = points[:1] + [(11.15, bottom + .12), points[1], (15.85, bottom + .12)] + points[2:]
        labels = ["wet_i", "low_i", "low_o", "wet_o"] + labels[2:]
    sizes = {side: min(mesh, .175) for side in labels}
    if number == 1:
        sizes.update(wet_i=.04, wet_o=.04)
    root_map = {1: (r1_root, ["low_i", "inner"]),
                3: (r3_root, ["high_i", "high_o", "inner"])}
    if number in root_map:
        rsize, redges = root_map[number]
        if rsize > 0:
            for e in redges:
                if e in sizes:
                    sizes[e] = rsize
    return deck.polygon(f"R{number} packing", points, labels, 1, sizes)


# FPP pairs grouped along the communication path. Real constant -> upstream z.
# Stage r1 seeds only R1 interfaces open to the high-pressure cavity; r2/r3 are
# activated in sequence once the upstream interface has been checked for cutoff.
# Upstream z per pair: shaft side (contact to shaft) ends at -x.466, housing side
# at -x.450. REAL12/13 are R1-to-lower-support backseat faces, NOT open to the
# high-pressure cavity, so they are never seeded.
FPP_STAGES = {
    "r1": {3: -18.466, 14: -18.450},
    "r2": {4: -13.466, 15: -13.450, 6: -13.466, 7: -13.450},
    "r3": {5: -8.466, 16: -8.450, 8: -8.466, 9: -8.450},
}
FPP_STAGE_ORDER = ["r1", "r2", "r3"]


def make_model(args):
    deck = Deck(args.job, args.mesh, args.fkn, args.pinball, args.fpp_ke14, args.mat_level, args.contact_alag)
    interference = args.interference_um / 1000.0
    bottoms = [-18.45, -13.45, -8.45]
    bores = [11.0 - interference + args.wear_um[i] / 1000.0 for i in range(3)]
    ends = [0.8 * (b - 11.0) for b in bores]
    seed_z = {3: bottoms[0] + ends[0], 14: bottoms[0],
              4: bottoms[1] + ends[1], 15: bottoms[1], 6: bottoms[1] + ends[1], 7: bottoms[1],
              5: bottoms[2] + ends[2], 16: bottoms[2], 8: bottoms[2] + ends[2], 9: bottoms[2]}
    rings = [packing(deck, i + 1, bottoms[i], bores[i], args.mesh, args.root_r1_mm, args.root_r3_mm) for i in range(3)]
    r1, r2, r3 = rings
    shaft = deck.polygon("13Cr shaft, fixed at cut end", [(0,-33),(11,-33),(11,-28),(11,-18.45),
                         (11,-13.45),(11,-8.45),(11,-3.45),(11,6),(0,6)],
                         ["base","bottom","feed","r1","r2","r3","exit","cap","axis"], 2,
                         {side: .16 for side in ("r1", "r2", "r3")})
    # Gland meridian back to STEP nominal coordinates. Seating action is carried
    # ONLY by the LS1 displacement (--preload-stroke). --gland-offset-mm reproduces
    # the legacy -0.060 mm geometric axial shift as a separate comparison case.
    go = args.gland_offset_mm
    gland = deck.polygon("Seated C45 follower, STEP nominal meridian, no dowel holes",
                         [(11.2,-3.133174+go),(13.5,-1.400000+go),(15.8,-3.133174+go),
                          (15.8,4.500000+go),(11.2,4.500000+go)],
                         ["low_i","low_o","outer","top","bore"], 4,
                         {"low_i":.15,"low_o":.15})
    # Fixed stop seat lower face z=4.500, r11.2-15.8 (A22-04/A22-23 opposing
    # face). Built only under --backstop; the no-backstop baseline carries no
    # dummy fixed block.
    stop = None
    if args.backstop:
        stop = deck.polygon("Fixed stop seat opposing gland top (STEP nominal z=4.5)",
                             [(11.2,4.500),(15.8,4.500),(15.8,5.500),(11.2,5.500)],
                             ["stop_face","stop_out","stop_top","stop_in"], 4,
                             {"stop_face":.15})
    support = deck.polygon("C45 lower support based on A22-03/A22-22 STEP",
                           [(11.15,-28),(15.85,-28),(15.85,-18.33),(13.5,-16.45),(11.15,-18.33)],
                           ["base","outer","high_o","high_i","inner"], 4,
                           {"high_o":.15,"high_i":.15})
    housing = deck.polygon("C45 continuous housing idealization, bore radius from STEP",
                           [(16,-22),(32,-22),(32,4.5),(16,4.5),(16,-3.45),(16,-8.45),
                            (16,-13.45),(16,-18.45)],
                           ["base","outside","cap","gland","r3","r2","r1","feed"], 4,
                           {side:.16 for side in ("r1", "r2", "r3")})
    deck.add("ALLSEL,ALL", "AMESH,ALL")

    for index, (ring, shell_face) in enumerate(zip(rings, ["r1","r2","r3"])):
        deck.pair(index+3, ring["inner"], shaft[shell_face], f"R{index+1} to shaft")
        deck.pair(index+14, ring["outer"], housing[shell_face], f"R{index+1} to housing")
    for bottom, upper, name, first in ((r1,r2,"R1 to R2",6),(r2,r3,"R2 to R3",8)):
        for offset, side in enumerate(("i","o")):
            deck.pair(first+offset, bottom["high_"+side], upper["low_"+side], name+" "+side)
    for offset, side in enumerate(("i","o")):
        deck.pair(10+offset, r3["high_"+side], gland["low_"+side], "R3 to follower "+side)
        deck.pair(12+offset, r1["low_"+side], support["high_"+side], "R1 to A22-03 "+side)
    deck.pair(17, gland["outer"], housing["gland"], "follower to housing guide")
    if args.backstop:
        # One-way +Y backstop: follower top edge (active) vs fixed stop seat face.
        # Target face shares the r11.2-15.8 band of the gland top (STEP z=4.5).
        deck.pair(18, gland["top"], stop["stop_face"], "follower +Y backstop")

    # Structural supports and guides.
    deck.constrain(shaft["base"], "SHAFT_BASE", axial=True)
    deck.constrain(shaft["axis"], "SHAFT_AXIS", radial=True)
    deck.constrain(support["base"], "SUPPORT_BASE", radial=True, axial=True)
    deck.constrain(housing["base"], "HOUSING_BASE", radial=True, axial=True)
    if stop is not None:
        deck.constrain(stop["stop_top"], "STOP_TOP", radial=True, axial=True)
    deck.constrain(gland["bore"], "GLAND_BORE", radial=True)
    # Gland top: node component only; axial DOF is applied temporarily in LS1 and deleted in LS2.
    deck.make_node_component(gland["top"], "GLAND_TOP")
    # Gland packing-contact edge, read back for follower displacement in postprocessing.
    deck.make_node_component(gland["low_i"], "GLAND_LOW_I")
    deck.make_node_component(gland["low_o"], "GLAND_LOW_O")

    # Inlet structural pressure overlays.
    for side in (r1["wet_i"], shaft["feed"], support["inner"]):
        deck.overlay(side, 4, 90, 4)
    if args.inlet == "both":
        for side in (r1["wet_o"], support["outer"], housing["feed"]):
            deck.overlay(side, 4, 90, 4)
    elif args.inlet == "backface":
        deck.overlay(support["base"], 4, 90, 4)
    deck.overlay(gland["top"], 4, 91, 4)

    deck.add("ESEL,S,TYPE,,4", "ESEL,R,REAL,,90", "CM,INLET_LOAD,ELEM", "ALLSEL,ALL",
             "ESEL,S,TYPE,,4", "ESEL,R,REAL,,91", "CM,PRELOAD_FACE,ELEM", "ALLSEL,ALL",
             "*GET,NN,NODE,0,COUNT", "*GET,NE,ELEM,0,COUNT", "/COM,MODEL_NODES=%NN% ELEMENTS=%NE%", "FINISH")

    top_pressure = args.preload / (math.pi * (15.8**2 - 11.2**2))

    deck.add("RLIST", "ALLSEL,ALL",
             "/SOLU", "ANTYPE,STATIC", "NLGEOM,ON", "NROPT,UNSYM", "NEQIT,50", "LNSRCH,ON",
             "AUTOTS,ON", "KBC,0", "CNVTOL,F,,0.005,2", "OUTRES,ALL,ALL", "CNCHECK,DETAIL")

    # --- LS1: seating displacement: push gland -Y to seat against R3 front lip ---
    deck.add("CMSEL,S,GLAND_TOP", f"D,ALL,UY,-{args.preload_stroke:g}", "ALLSEL,ALL",
             "NSUBST,20,100,10", "TIME,1", "SOLVE")

    # --- LS2: switch to equivalent spring face pressure, force balance ---
    if args.smooth_release:
        # LS2a: hold seating DOF, ramp spring face pressure; LS2b: release DOF, hold & balance.
        deck.add("CMSEL,S,PRELOAD_FACE", f"SFE,ALL,1,PRES,,{top_pressure:.10g},{top_pressure:.10g}",
                 "ALLSEL,ALL", "PRED,OFF", "NSUBST,20,100,10", "TIME,1.5", "SOLVE")
        deck.add("DDELE,GLAND_TOP,UY", "ALLSEL,ALL",
                 "PRED,OFF", "NSUBST,35,250,20", "TIME,2", "SOLVE")
    else:
        deck.add("DDELE,GLAND_TOP,UY", "ALLSEL,ALL",
                 "CMSEL,S,PRELOAD_FACE", f"SFE,ALL,1,PRES,,{top_pressure:.10g},{top_pressure:.10g}",
                 "ALLSEL,ALL", "PRED,OFF", "NSUBST,35,250,20", "TIME,2", "SOLVE")

    # --- LS3: inlet pressure (+ FPP) ---
    deck.add("CMSEL,S,INLET_LOAD", f"SFE,ALL,1,PRES,,{args.pressure:g},{args.pressure:g}",
             "SFELIST,ALL,PRES", "ALLSEL,ALL")
    if args.fpp:
        add_inlet_fpp(deck, args.pressure, args.fpp_stage, args.fpp_lip, seed_z, args.fpp_link)
    deck.add(f"DELTIM,{args.dtinit:g},{args.dtmin:g},{args.dtmax:g}",
             "TIME,3", "SOLVE", "FINISH", "SAVE", "/POST1", "SET,LIST")

    add_postprocessing(deck)
    return "\n".join(deck.lines) + "\n"


def _active_pairs(stage, lip="both", zmap=None):
    act = {}
    if stage == "all":
        reached = len(FPP_STAGE_ORDER) - 1
    else:
        reached = FPP_STAGE_ORDER.index(stage)
    for i, st in enumerate(FPP_STAGE_ORDER):
        if i <= reached:
            pairs = {real: zmap[real] for real in FPP_STAGES[st]}
            # lip=inner seeds only the R1 inner-lip / shaft interface (REAL3);
            # lip=both adds the R1 outer-lip / housing interface (REAL14).
            if st == "r1" and lip == "inner":
                pairs.pop(14, None)
            act.update(pairs)
    return act


def add_inlet_fpp(deck, pressure, stage, lip="both", zmap=None, link="seed"):
    # PPCN (real const 27) = penetration criterion; FPAT (28) = ramp acting time
    # fraction. STA=1 marks the upstream endpoint directly facing the high-pressure
    # cavity; STA=-1 holds an interface dormant until upstream communication reaches it.
    # link=seed: only seeded pairs carry an FPP field. link=full: every pair on the
    # path carries an FPP field, but only the true R1 inlet endpoint is seeded (STA=1);
    # downstream endpoints stay STA=-1 and are reached by propagation, not by a forced
    # high-pressure seed.
    seed = _active_pairs(stage, lip, zmap)
    if link == "full":
        linkpairs = {}
        for st in FPP_STAGES:
            linkpairs.update({real: zmap[real] for real in FPP_STAGES[st]})
    else:
        linkpairs = dict(seed)
    for real, zstart in linkpairs.items():
        zseed = seed.get(real)
        deck.add("RMODIF,%d,27,0" % real, "RMODIF,%d,28,0.02" % real)
        deck.add("ESEL,S,REAL,,%d" % real, f"SFE,ALL,1,PRES,,{pressure:g},{pressure:g}",
                 "SFE,ALL,2,PRES,,-1,-1", "*GET,NEP,ELEM,0,COUNT", "IE=0", "*DO,JJ,1,NEP",
                 "IE=ELNEXT(IE)", "*GET,NI,ELEM,IE,NODE,1",
                 "*GET,NJ,ELEM,IE,NODE,2", "*GET,ZI,NODE,NI,LOC,Y", "*GET,ZJ,NODE,NJ,LOC,Y")
        if zseed is not None:
            deck.add(f"ZSTART={zseed:g}", "SI=-1", "SJ=-1",
                     "ZIERR=ABS(ZI-ZSTART)", "*IF,ZIERR,LT,1E-3,THEN", "SI=1", "*ENDIF",
                     "ZJERR=ABS(ZJ-ZSTART)", "*IF,ZJERR,LT,1E-3,THEN", "SJ=1", "*ENDIF")
        else:
            deck.add("SI=-1", "SJ=-1")
        deck.add("SFE,IE,2,PRES,,SI,SJ", "*ENDDO", "ALLSEL,ALL")


def _contact_dump(deck, step):
    deck.add("ALLSEL,ALL", f"SET,{step},LAST",
             "*GET,TNOW,ACTIVE,0,SET,TIME",
             f"*CFOPEN,contact_ls{step},csv",
             "*VWRITE,'elem'", "%C,pair,r1,z1,r2,z2,cpres,stat,gap,pen,fprs_i,fprs_j",
             "ESEL,S,TYPE,,3", "ETABLE,ERAS", "ETABLE,PC,CONT,PRES", "ETABLE,ST,CONT,STAT",
             "ETABLE,GP,CONT,GAP", "ETABLE,PE,CONT,PENE", "ETABLE,FPIN,NMISC,35", "ETABLE,FPJN,NMISC,36",
             "*GET,NEP,ELEM,0,COUNT", "IE=0", "*DO,JJ,1,NEP", "IE=ELNEXT(IE)",
             "*GET,IREAL,ELEM,IE,ATTR,REAL", "*GET,NI,ELEM,IE,NODE,1", "*GET,NJ,ELEM,IE,NODE,2",
             "*GET,XI,NODE,NI,LOC,X", "*GET,ZI,NODE,NI,LOC,Y", "*GET,XJ,NODE,NJ,LOC,X",
             "*GET,ZJ,NODE,NJ,LOC,Y", "*GET,PCVAL,ELEM,IE,ETAB,PC", "*GET,STVAL,ELEM,IE,ETAB,ST",
             "*GET,GPVAL,ELEM,IE,ETAB,GP", "*GET,PEVAL,ELEM,IE,ETAB,PE", "*GET,FPIVAL,ELEM,IE,ETAB,FPIN",
             "*GET,FPJVAL,ELEM,IE,ETAB,FPJN",
             "*VWRITE,IE,IREAL,XI,ZI,XJ,ZJ,PCVAL,STVAL,GPVAL,PEVAL,FPIVAL,FPJVAL",
             "(F7.0,',',F4.0,5(',',F9.4),',',F5.1,4(',',F10.5))", "*ENDDO", "*CFCLOS", "ALLSEL,ALL")
    deck.add(f"*CFOPEN,loads_ls{step},csv",
             "*VWRITE,'group'", "%C,mean_q_or_uy,max_q_or_rf,fy_or_count")
    for part, label in (("SHAFT_BASE", "SHAFT"), ("SUPPORT_BASE", "SUPPORT"),
                        ("HOUSING_BASE", "HOUSING")):
        deck.add(f"CMSEL,S,{part}", "*GET,PN,NODE,0,COUNT", "SY=0", "RFY=0", "ND=0", "*DO,JJ,1,PN",
                 "ND=NDNEXT(ND)", "*GET,UD,NODE,ND,U,Y", "SY=SY+UD",
                 "*GET,RD,NODE,ND,RF,FY", "RFY=RFY+RD")
        deck.add("*ENDDO", "AV=SY/PN", f"*VWRITE,'{label}',AV,RFY,PN",
                 "(A,3(',',E15.7))", "ALLSEL,ALL")
    deck.add("CMSEL,S,GLAND_TOP", "*GET,PN,NODE,0,COUNT", "SY=0", "ND=0", "*DO,JJ,1,PN",
             "ND=NDNEXT(ND)", "*GET,UD,NODE,ND,U,Y", "SY=SY+UD", "*ENDDO",
             "AV=SY/PN", "*VWRITE,'GLAND',AV,0,PN", "(A,3(',',E15.7))", "ALLSEL,ALL")
    for part, label in (("GLAND_LOW_I", "GLAND_LOWI"), ("GLAND_LOW_O", "GLAND_LOWO")):
        deck.add(f"CMSEL,S,{part}", "*GET,PN,NODE,0,COUNT", "SY=0", "UYMAX=0", "ND=0", "*DO,JJ,1,PN",
                 "ND=NDNEXT(ND)", "*GET,UD,NODE,ND,U,Y", "SY=SY+UD", "UYMAX=MAX(UYMAX,UD)")
        deck.add("*ENDDO", "AV=SY/PN", f"*VWRITE,'{label}',AV,UYMAX,PN",
                 "(A,3(',',E15.7))", "ALLSEL,ALL")
    for real, label in ((10, "R10_FOLL_I"), (11, "R11_FOLL_O")):
        deck.add(f"ESEL,S,REAL,,{real}", "ETABLE,ERAS", "ETABLE,CFY,NMISC,22",
                 "*GET,PN,ELEM,0,COUNT", "SUMFY=0", "IE=0", "*DO,JJ,1,PN",
                 "IE=ELNEXT(IE)", "*GET,CF,ELEM,IE,ETAB,CFY", "SUMFY=SUMFY+CF", "*ENDDO",
                 f"*VWRITE,'{label}',0,SUMFY,PN", "(A,3(',',E15.7))", "ALLSEL,ALL")
    for part, label in (("INLET_LOAD", "INLET"), ("PRELOAD_FACE", "PRELOAD")):
        deck.add(f"CMSEL,S,{part}", "ETABLE,ERAS", "ETABLE,QAVG,SMISC,13", "*GET,PN,ELEM,0,COUNT",
                 "IE=0", "SUMQ=0", "MAXQ=0", "SUMFY=0", "*DO,JJ,1,PN", "IE=ELNEXT(IE)",
                 "*GET,Q,ELEM,IE,ETAB,QAVG", "SUMQ=SUMQ+Q", "MAXQ=MAX(MAXQ,Q)",
                 "*GET,NI,ELEM,IE,NODE,1", "*GET,NJ,ELEM,IE,NODE,2", "*GET,XI,NODE,NI,LOC,X",
                 "*GET,XJ,NODE,NJ,LOC,X", "*GET,DUI,NODE,NI,U,X", "*GET,DUJ,NODE,NJ,U,X",
                 "SUMFY=SUMFY+Q*ACOS(-1)*((XI+DUI)**2-(XJ+DUJ)**2)", "*ENDDO", "AV=SUMQ/PN",
                 f"*VWRITE,'{label}',AV,MAXQ,SUMFY", "(A,3(',',E15.7))", "ALLSEL,ALL")
    deck.add("*CFCLOS")


def add_postprocessing(deck):
    for step in (1, 2, 3):
        _contact_dump(deck, step)
    deck.add("FINISH", "/EXIT,NOSAVE")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--job", default="seal12")
    parser.add_argument("--pressure", type=float, default=12.0)
    parser.add_argument("--preload", type=float, default=176.03634283)
    parser.add_argument("--preload-stroke", type=float, default=0.15,
                        help="LS1 seating axial displacement mm (ASSUMED)")
    parser.add_argument("--interference-um", type=float, default=20.0,
                        help="single-side radial interference um (10 or 20)")
    parser.add_argument("--mesh", type=float, default=.34)
    parser.add_argument("--root-r1-mm", type=float, default=0.0,
                        help="local LESIZE target mm at R1 root (low_i/inner); 0=off")
    parser.add_argument("--root-r3-mm", type=float, default=0.0,
                        help="local LESIZE target mm at R3 tip (high_i/high_o/inner); 0=off")
    parser.add_argument("--fkn", type=float, default=.5)
    parser.add_argument("--pinball", type=float, default=0.0,
                        help="manual pinball radius (real const 3); 0=program auto")
    parser.add_argument("--dtinit", type=float, default=.010)
    parser.add_argument("--dtmin", type=float, default=.00025)
    parser.add_argument("--dtmax", type=float, default=.04)
    parser.add_argument("--inlet", choices=["inner", "both", "backface"], default="inner")
    parser.add_argument("--fpp", action="store_true")
    parser.add_argument("--fpp-stage", choices=["r1", "r2", "r3", "all"], default="all")
    parser.add_argument("--fpp-lip", choices=["inner", "both"], default="both",
                        help="inner=seed REAL3 only; both=seed REAL3+REAL14")
    parser.add_argument("--fpp-link", choices=["seed", "full"], default="seed",
                        help="seed=FPP field only on seeded pairs; full=field on all path pairs, seed only R1 inlet")
    parser.add_argument("--backstop", action="store_true",
                        help="one-way +Y backstop contact between follower top and housing cap")
    parser.add_argument("--gland-offset-mm", type=float, default=0.0,
                        help="legacy gland axial geometric offset mm (0=STEP nominal; -0.060 reproduces old case)")
    parser.add_argument("--fpp-ke14", type=int, default=3, choices=[0,1,2,3],
                        help="CONTA172 KEYOPT(14) fluid penetration behavior; 3=last converged, reseed each iteration")
    parser.add_argument("--wear-um", nargs=3, type=float, default=[0., 0., 0.])
    parser.add_argument("--mat-level", choices=["linear", "low", "mid", "high", "biso"], default="linear")
    parser.add_argument("--contact-alag", type=int, default=0, choices=[0,1,2],
                        help="CONTA172 KEYOPT(2): 0=pure penalty, 1=augmented Lagrange, 2=MPC(bonded only)")
    parser.add_argument("--smooth-release", action="store_true",
                        help="split LS2: ramp spring pressure while seating DOF held, then release")
    args = parser.parse_args()
    # FPP seed zstart is derived from the actual (possibly worn) bore/bottom above,
    # so FPP + wear are allowed together; the old unworn-geometry lock is removed.
    if any(not 0 <= h < 150 for h in args.wear_um):
        parser.error("Radial wear must be within [0, 150) um for this meridian")
    with args.output.open("x", encoding="ascii", newline="\n") as file:
        file.write(make_model(args))


if __name__ == "__main__":
    cli()
