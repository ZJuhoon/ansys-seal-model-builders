"""Reduce Mechanical APDL result sets for all single-ring overload cases."""
import argparse
import csv
import math
import re
from collections import defaultdict
from pathlib import Path


def get_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return [{key: float(value) for key, value in row.items()} for row in csv.DictReader(handle)]


def contiguous_width(elements, threshold):
    longest = current = 0.
    for nodes, pressure, length, _ in elements:
        if pressure >= threshold and all(point['status_node'] >= 2 for point in nodes):
            current += length
            longest = max(longest, current)
        else:
            current = 0.
    return longest


def lip_metrics(by_element, pair):
    elements = []
    clearances = []
    for nodes in by_element.values():
        endpoints = sorted((n for n in nodes if n['slot'] in (1, 2)), key=lambda n: n['z0_mm'])
        if len(endpoints) != 2:
            continue
        a, b = endpoints
        point = next((n for n in nodes if n['slot'] == 3), None)
        def distance(c, d):
            return math.hypot(c['r_mm'] - d['r_mm'], c['z_mm'] - d['z_mm'])
        if point is None:
            length = distance(a, b)
            area = math.pi * (a['r_mm'] + b['r_mm']) * length
        else:
            first, second = distance(a, point), distance(point, b)
            length = first + second
            area = math.pi * ((a['r_mm'] + point['r_mm']) * first + (point['r_mm'] + b['r_mm']) * second)
        elements.append((endpoints, max(a['p_element_MPa'], 0), length, area))
        if pair == 3:
            clearances.extend((n['r_mm'] - 11.0) * 1000 for n in nodes)
        elif pair == 14:
            clearances.extend((16.0 - n['r_mm']) * 1000 for n in nodes)
    elements.sort(key=lambda item: item[0][0]['z0_mm'])
    if not elements:
        return {}
    endpoints = [n for pair_nodes, _, _, _ in elements for n in pair_nodes]
    closed = [all(n['status_node'] >= 2 for n in e[0]) for e in elements]
    p_in = endpoints[0]['fpp_MPa']
    p_exit = endpoints[-1]['fpp_MPa']
    out = {
        'closed_elements': sum(closed), 'total_elements': len(elements),
        'closed_endpoints': sum(n['status_node'] >= 2 for n in endpoints), 'total_endpoints': len(endpoints),
        'radial_area_avg_MPa': sum(e[1] * e[3] for e in elements) / sum(e[3] for e in elements),
        'radial_peak_MPa': max(e[1] for e in elements),
        'band_at_or_above_22_mm': contiguous_width(elements, 22),
        'p_in_MPa': p_in, 'p_exit_MPa': p_exit,
        'wet_axial_extent_mm': max((n['z0_mm'] for n in endpoints if n['fpp_MPa'] >= 0.1), default=0),
        'min_clearance_um': min(clearances, default=float('nan')),
        'max_clearance_um': max(clearances, default=float('nan')),
    }
    if pair == 3:
        geometry_open = min(clearances) > 1.0 and out['closed_endpoints'] == 0
        if geometry_open and p_exit > 1.0:
            out['shaft_path'] = 'open_and_wet_to_exit'
        elif out['closed_elements'] > 0 and p_exit < 0.1:
            out['shaft_path'] = 'blocked_at_contact'
        else:
            out['shaft_path'] = 'indeterminate'
    return out


def summarize(folder):
    if not (folder / 'state.csv').is_file() or not (folder / 'lip.csv').is_file():
        return []
    states = [row for row in get_csv(folder / 'state.csv') if row['sub'] < 999999]
    by_state = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for row in get_csv(folder / 'lip.csv'):
        by_state[int(row['idx'])][int(row['real'])][int(row['elem'])].append(row)
    deck = (folder / 'ring.inp').read_text(encoding='ascii')
    force = None
    loaded = re.search(r'(?m)^F,UPPER,FY,(-[\d.]+)\s*$', deck)
    if loaded:
        force = abs(float(loaded[1]))
    full_pressure = 'SFE,ALL,1,PRES' in deck
    full_end = any(s['time'] == 10 and abs(lip_metrics(by_state[int(s['idx'])][3], 3).get('p_in_MPa', 0) - 20) < 0.05 for s in states)
    for state in states:
        if int(state['idx']) not in by_state:
            continue
        time = state['time']
        if time < 1:
            continue
        phase = ('approach' if time < 2 else 'compression' if time < 3 else 'unloaded'
                 if time <= 8 else 'pressure_ramp' if time <= 9 else 'full_pressure_hold')
        for pair, rows in sorted(by_state[int(state['idx'])].items()):
            if pair not in (3, 14):
                continue
            metrics = lip_metrics(rows, pair)
            if not metrics:
                continue
            yield {
                'case': folder.name, 'phase': phase, 'admissible_20MPa_endpoint': full_end,
                'fluid_enabled': full_pressure, 'load_step': int(state['ls']), 'substep': int(state['sub']),
                'time': time, 'contact_pair': pair,
                'upper_axial_force_N': force if force is not None and time >= 8 else -state['gland_rf_N'],
                'gland_displacement_mm': state['gland_u_mm'],
                'support_axial_force_N': state['shaft_rf_N'] + state['bore_rf_N'] + state['seat_rf_N'],
                'max_equivalent_plastic_strain': state['peq_max'],
                'volume_fraction_plastic_ge_0p2pct': state['peq_ge002_vol_frac'],
                **metrics,
            }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('cases', nargs='*')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    paths = [args.root / case for case in args.cases] if args.cases else sorted(args.root.iterdir())
    rows = [row for path in paths if path.is_dir() for row in summarize(path)]
    if not rows:
        raise SystemExit('No postprocessed cases')
    if args.output:
        with args.output.open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    for case in dict.fromkeys(row['case'] for row in rows):
        shaft = [r for r in rows if r['case'] == case and r['contact_pair'] == 3]
        peak = max([r for r in shaft if r['phase'] == 'compression'], key=lambda r: r['time'], default=None)
        if not peak:
            continue
        last = shaft[-1]
        unloaded = next((r for r in shaft if r['time'] == 8), None)
        print('{:<26} Fpeak={:8.1f} N  ppeak_avg={:7.3f} MPa  t_end={:8.5f}  U8={:+8.5f}  end avg={:7.3f}  in/out={:6.3f}/{:6.3f}  minG={:7.3f}  end={}'.format(
            case, peak['upper_axial_force_N'], peak['radial_area_avg_MPa'], last['time'],
            unloaded['gland_displacement_mm'] if unloaded else math.nan, last['radial_area_avg_MPa'], last['p_in_MPa'], last['p_exit_MPa'],
            last['min_clearance_um'], last['shaft_path']))
