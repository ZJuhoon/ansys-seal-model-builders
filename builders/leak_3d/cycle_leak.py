"""Conservative quasi-steady thin-film calculation for the three motion phases."""
import csv
from pathlib import Path
import math
import sys

import numpy as np

from phase_flow import Film, PHASES, RADIUS, CIRCUMFERENCE, TO_UL_MIN
from leak_physics import MATERIALS
from post_contact import read_pilot, quadratic_minimum, nodes_from_segments, csv_rows

ROOT = Path.cwd()
THRESHOLD = 10.
CASES = {
    0.: 'h00_fpp', 20.: 'h20_nodal_fpp', 21.: 'h21_nodal_fpp',
    21.5: 'h21p5_nodal_fpp', 21.75: 'h21p75_nodal_fpp_fine',
    21.78: 'pressure_life/w21p78', 21.8: 'pressure_life/w21p8',
    21.83: 'pressure_life/w21p83', 21.86: 'pressure_life/w21p86',
    21.875: 'h21p875_nodal_fpp_fine',
    21.925: 'detect10mg/h21p925', 21.965: 'detect10mg/h21p965',
    22.: 'h22_nodal_fpp_fine', 23.: 'h23_nodal_fpp',
    24.: 'h24_nodal_fpp', 25.: 'h25_nodal_fpp',
}


def positive_segments(segments, divisions=4):
    points = []
    for segment in segments:
        z = (segment.z0, segment.zm, segment.z1)
        g = (segment.gap0, segment.gapm, segment.gap1)
        x = np.linspace(z[0], z[-1], divisions+1)
        u = (x-z[0])/(z[-1]-z[0])
        v = (z[1]-z[0])/(z[-1]-z[0])
        values = (g[0]*(u-v)*(u-1)/v + g[1]*u*(u-1)/(v*(v-1))
                  + g[2]*u*(u-v)/(1-v))
        points.extend(zip(np.round(x, 8), values))
    nodes = {}
    for z, gap in points:
        nodes[z] = min(gap, nodes.get(z, gap))
    profile = np.array(sorted(nodes.items()))
    # Do not use overlapping projections of distinct rings as an open shortcut.
    # At their transitions keep the smallest reconstructed axial clearances.
    dx = np.diff(profile[:, 0])*1e-3
    gaps = (profile[:-1, 1] + profile[1:, 1])*0.5e-6
    return gaps, dx


def film_flow(film, gaps, dx, phase, pressure=20e6, transport=1.):
    """p>=0 relative to air; liquid fraction <=1; unique constant liquid flux."""
    axial = phase.speed_axial
    speed = math.hypot(axial, RADIUS*phase.omega)
    eta, tangent = film.viscosity(speed/gaps)
    axial_fraction = (axial/speed)**2 if speed else 0
    inv_mu = (1-axial_fraction)/eta + axial_fraction/tangent
    resist = 12*dx/(CIRCUMFERENCE*gaps**3*inv_mu)
    drag = 0.5*CIRCUMFERENCE*gaps*axial*transport
    if axial == 0 or transport == 0:
        return pressure/sum(resist), 1., 0., pressure
    if axial > 0:
        def profile(q):
            p, min_fraction, peak = 0., 1., 0.
            for r, d in zip(resist[::-1], drag[::-1]):
                prev = p+r*(q-d)
                if prev < 0:
                    min_fraction = min(min_fraction, (q+p/r)/d)
                    p = 0.
                else:
                    p = prev
                peak = max(peak,p)
            return p, min_fraction, peak
        target = pressure
    else:
        def profile(q):
            p, min_fraction, peak = pressure, 1., pressure
            for r, d in zip(resist, -drag):
                nxt = p-r*(q+d)
                if nxt < 0:
                    frac = (p/r-q)/d
                    if frac < 0:
                        return -1., 0., peak
                    min_fraction = min(min_fraction, frac)
                    p = 0.
                else:
                    p = nxt
                peak = max(peak,p)
            return -p, min_fraction, peak
        target = 0.
        if profile(1e-32)[0] < 0:
            return 0., 0., 0., pressure
    lo, hi = 0., pressure/sum(resist)+max(abs(drag))
    for _ in range(64):
        mid = (lo+hi)*.5
        if profile(mid)[0] >= target:
            hi = mid
        else:
            lo = mid
    q = (lo+hi)*.5
    achieved, fraction, peak = profile(q)
    return q, fraction, achieved-target, peak


def evaluate(film, gaps, dx, phase, cap):
    """Solve for the largest entrainment multiplier within the chosen peak-pressure scenario."""
    if cap == 0:
        return 0., film_flow(film,gaps,dx,phase,transport=0.)
    raw = film_flow(film,gaps,dx,phase)
    if phase.speed_axial <= 0 or raw[3] <= cap:
        return 1., raw
    lower, upper = 0.,1.
    for _ in range(23):
        probe = (lower+upper)*.5
        if film_flow(film,gaps,dx,phase,transport=probe)[3] > cap:
            upper = probe
        else:
            lower = probe
    return lower, film_flow(film,gaps,dx,phase,transport=lower)


def run(project, out, divisions, cutoff=22.):
    values, states = [], []
    feed_reference = {}
    with project.open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            feed_reference[(float(row['wear_um']),row['grade'])] = float(row['mg_per_1000_feed'])
    cases = list(CASES.items())
    cases += [(-16.75, 'initial14mpa/i36p75_f176p036_s0p15'),
              (5., 'pressure_life/i15p0r'), (10., 'pressure_life/i10p0r'), (15., 'pressure_life/i5p0r'),
              (20., 'pressure_life/i0p0r'), (22., 'pressure_life/i-2p0r'),
              (24., 'pressure_life/i-4p0r')]
    for wear, case in sorted(cases):
        if wear > cutoff and 'pressure_life/' not in case:
            continue
        folder = ROOT/case
        phase_geometry = []
        for name, end_time, phase in zip(('feed','inject','return'), (4.,5.,6.), PHASES):
            stamp = folder/(name+'_time.txt')
            if not stamp.exists() or float(stamp.read_text().strip())!=end_time:
                break
            segs = read_pilot(folder,name)
            gaps = np.array([min(quadratic_minimum(s) for s in segs if s.ring==ring) for ring in (1,2,3)])
            means = np.array([sum(s.pressure*s.area for s in segs if s.ring==ring)
                              /sum(s.area for s in segs if s.ring==ring) for ring in (1,2,3)])
            phase_geometry.append((name, phase, segs, gaps, means))
        if len(phase_geometry)!=3:
            continue
        for name, phase, segs, minimum, pressures in phase_geometry:
            closed = min(minimum)<=0
            if not closed:
                gaps, dx = positive_segments(segs, divisions)
                if min(gaps)<=0:
                    raise ValueError(f'Nonpositive gaps after quadrature at wear {wear:g}')
            states.append(dict(case=case,equivalent_wear_um=wear,stage=name,blocked=closed,
                               gap_R1_um=minimum[0],gap_R2_um=minimum[1],gap_R3_um=minimum[2],
                               R1_MPa=pressures[0],R2_MPa=pressures[1],R3_MPa=pressures[2]))
            for grade in MATERIALS:
                fluid = Film(grade)
                for cap in (0,20e6,30e6,40e6,math.inf):
                    multiplier, result = ((0.,(0.,1.,0.,20e6)) if closed else
                                          evaluate(fluid,gaps,dx,phase,cap))
                    q, frac, err, peak = result
                    if not (q>=0 and 0<=frac<=1.00001 and abs(err) < 1e-2):
                        raise ValueError(f'Film solver failed at {case}/{name}/{grade}/{cap}: {result}')
                    dose = q*MATERIALS[grade].density*phase.duration*1e9
                    if name=='feed' and (wear,grade) in feed_reference:
                        dose_use = feed_reference[(wear,grade)]
                        method = 'Fluent'
                    else:
                        dose_use = dose
                        method = 'Blocked' if closed else 'Reduced-order film'
                    values.append(dict(case=case,equivalent_wear_um=wear,grade=grade,stage=name,
                                       scenario_MPa=cap*1e-6,method=method,duration_s=phase.duration,
                                       film_gap_um=min(minimum),entrainment_multiplier=multiplier,
                                       film_fraction_min=frac,outer_flux_m3_s=q,
                                       film_mg_per_1000=dose,use_mg_per_1000=dose_use,
                                       closure_residual_Pa=err,film_peak_gauge_MPa=peak*1e-6))
    csv_rows(out/'phase_flow.csv',values)
    csv_rows(out/'contact_states.csv',states)
    totals=[]
    case_coordinates = sorted({(rec['equivalent_wear_um'], rec['case']) for rec in values})
    for wear, case in case_coordinates:
        for grade in MATERIALS:
            for cap in (0,20,30,40,math.inf):
                phases=[rec for rec in values if rec['equivalent_wear_um']==wear
                        and rec['case']==case and rec['grade']==grade and rec['scenario_MPa']==cap]
                total = sum(rec['use_mg_per_1000'] for rec in phases)
                totals.append(dict(case=case,equivalent_wear_um=wear,grade=grade,scenario_MPa=cap,feed=phases[0]['use_mg_per_1000'],
                                   inject=phases[1]['use_mg_per_1000'],retreat=phases[2]['use_mg_per_1000'],
                                   total=total))
    csv_rows(out/'cycle_dose.csv',totals)
    for row in totals:
        if 21.75 <= row['equivalent_wear_um'] <= 22:
            print(row)


if __name__=='__main__':
    ROOT = Path(sys.argv[4]) if len(sys.argv)>4 else Path(sys.argv[2]).parent
    run(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 4)
