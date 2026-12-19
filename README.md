# ANSYS Seal FEA — Model Builders & Result Parsers

Parametric **APDL deck generators** and **output parsers** for axisymmetric and 3D seal contact
analysis: a three-ring V-packing sealing a reciprocating shaft against medium pressure.

## Why this exists

A seal contact model is not one input file — it is a **family of cases**: wear depth × interference ×
mesh size × material model × load path. Building them by hand in the GUI does not scale and is not
reproducible. These scripts turn the whole loop into code:

```
parameters (CLI)
      │
      ▼
  builder  ──►  ring.inp / seal12.inp        (APDL decks, text, diff-able)
      │
      ▼
  mapdl -b -i deck.inp -o run.out            (headless solve)
      │
      ▼
  parser   ──►  contact pressure / gap / reaction  ──►  CSV  ──►  plot
```

The decks are written as plain ASCII APDL, so a case can be reviewed, diffed between revisions and
re-run years later — unlike a Workbench project file.

---

## Builders

| Script | What it builds |
|---|---|
| `build_supported_case.py` | Full three-ring model with a **compliant CAD-derived support**. Three load steps: seating displacement → spring-force release (the gland then rides on force balance instead of being locked by `UY=0`) → inlet pressure. Seeded FPP path on the wetted interfaces. Material levels: `linear` / `miso` / `biso`. |
| `build_single_ring.py` | Single-ring axial compression test on a CAD ring profile. Parametric mesh, travel, yield stress, interference; shaft / bore / lower / upper tooling modelled as separate contact bodies. |
| `build_recovery.py` | Re-seal (recovery) case: load, unload, then re-apply preload and check whether the contact path re-closes. |
| `gen_three_ring.py` | Three-ring variant generator for the verification matrix. |
| `gen_mesh_sens.py` | Mesh-sensitivity matrix (element size sweep) from an existing case set. |
| `gen_sweep_v2.py` | Generic parameter-sweep matrix generator. |
| `gen_wear_minimal.py` | Minimal wear-depth case, used as the reduced model for wear studies. |
| `gen_verify_cases.py` | Verification cases (baseline, contact-algorithm, boundary-condition contrasts). |

All builders are `argparse`-driven and write their decks into a directory given on the command line.

## Parsers

| Script | Output |
|---|---|
| `parse_three_ring.py` | Per-ring contact pressure, gap and contact state |
| `parse_sweep_v2.py` | Parameter-sweep results → one CSV row per case |
| `parse_mesh_sens.py` | Mesh-sensitivity table (pressure vs. reaction vs. element size) |
| `parse_stress_v2.py` | Stress and equivalent-plastic-strain extraction |
| `parse_verify.py` | Verification-case comparison |
| `parse_gap_profile.py` | Gap distribution along the lip band |
| `parse_reactions.py` | Reaction-force closure |
| `summarize_recovery.py` | Recovery-case summary (re-seal force, contact re-closure) |
| `plot_stress_v2.py` | Figures from the parsed CSVs |

---

## Modelling conventions

- **Units: N · mm · MPa.** Density in t/mm³ (`kg/m³ × 1e-9`).
- **Element set:** `PLANE183` (axisymmetric, `KEYOPT(3)=1`), `TARGE169` / `CONTA172` for contact,
  `SURF153` for fluid-penetration pressure (FPP) on the wetted interface.
- **Contact:** penalty or augmented Lagrange selectable through the builder flags; `KEYOPT(14)` is
  used to seed the FPP path.
- **Load path:** the preload is applied as displacement first and then released as a force, so the
  gland settles into equilibrium rather than being over-constrained by a fixed boundary — this is
  what makes the reported reaction force meaningful.
- **Material:** linear elastic filled PTFE (`E = 700 MPa`, `ν = 0.42`) plus a dual-linear plastic
  proxy (`σ_y ≈ 10.7 MPa`, `E_t ≈ 235 MPa`). The proxy is a **sensitivity input derived from a vendor
  datasheet**, not a calibrated constitutive law — the READMEs of the analysis repositories spell out
  which quantities are assumed.

## Quick start

```bash
# 1. generate a single-ring compression deck
python builders/build_single_ring.py out/single_ring --mesh 0.2 --travel 0.6

# 2. solve headless (ANSYS on PATH)
mapdl -b -i out/single_ring/ring.inp -o out/single_ring/ring.out

# 3. parse the result
python postproc/parse_three_ring.py out/single_ring/ring.out
```

`examples/single_ring/` contains a real generated deck pair (`ring.inp`, `read_ring.inp`) produced by
the command above, so you can read the output format without installing ANSYS.

## Paths

Scripts use relative roots (`./runs/...`, `./post1/...`). Edit the constants at the top of a script or
pass the directory on the command line. No absolute paths are hard-coded.

## Requirements

- **ANSYS Mechanical APDL 2025 R2** — the decks use FPP (`SURF153`) and contact `KEYOPT(14)`, so older
  releases may need edits.
- **Python 3.10+** — builders use only the standard library; parsers use `numpy` / `matplotlib`.

## Limits

- The geometry comes from a **proprietary STEP model that is not included**. Decks here are
  illustrative — run them as a template, not as a reproduction of a specific analysis.
- The model is an **equivalent axisymmetric** idealisation: no split lines, no eccentricity, no 3D
  parallel leak channels.
- Wear is applied as a prescribed depth on the lip band, not as a coupled wear–contact evolution.
- Nothing here is validated against bench measurements; the companion repositories state the
  evidence level of each result.

---

## Added 2026-12-18 — 3D solid generator and preload-sweep study scripts

### `builders/three_d/` — 360° solid model from the STEP seal core

| File | Role |
|---|---|
| `geometry.py` | reads `core.step` (`MANIFOLD_SOLID_BREP` entities) and extracts the ring cross-section profiles |
| `split32.py` / `nominal32.py` | 360° solid generator with a circumferential cut (20 µm interference vs nominal Ø22 bore), `SOLID185 + CONTA174/TARGE170` |
| `solid32.py` | same without the cut (contrast) |
| `full36.py` | finer-mesh, different seating path variant |
| `test3d.py` | small test generator |
| `post.py` | reads `solve.out`, contact-pressure `press.csv`, exports per-sector / per-element results |
| `angles.py`, `sector.py` | sector selection and angle mapping |
| `compare.py`, `report.py`, `package.py`, `audit.py` | 2D-vs-3D comparison, report/atlas, packaging, audit |
| `plot.inp`, `validation.txt` | plotting deck and the validation record |

### `builders/preload_sweep/` — radial-pressure optimisation study

| File | Role |
|---|---|
| `analysis.py` | reads every load-step result, builds the pressure / stroke / band tables and the wear interpolation |
| `evidence.py` | selection check and figures (26 MPa candidate, 10,200 N direct re-check) |
| `weekly_check.py`, `checkhigh.py` | adjustment-interval check and high-load extrapolation |
| `review.py` | re-review of selected cases |
| `180006.csv` | disc-spring force–stroke curve used for the sweep |

> These scripts are written for the research workflow rather than as a general CLI: they expect
> `./runs/preload_sweep` (or `./runs/...`) and `./out/...` relative roots and a local
> `core.step`. The STEP geometry, solver databases and result media stay out of this repository,
> as before.

### `builders/leak_3d/` — 3D first-leak pipeline (Leak10 study)

The scripts behind the 2026-12-19 3D first-leak estimate (≈ 31 400 cycles at 10 200 N).

| File | Role |
|---|---|
| `h14.py`, `h28.py`, `h30.py`, `h40.py`, `h80.py` | 360° solid generators for each wear depth (SOLID185 + CONTA174, 32 sectors, 0.12 mm cuts) |
| `ray.py` | narrow-strip radial gap between the deformed shaft surface and the lip surface at the same angle |
| `paths.py` | chains the three ring gaps in series; a path counts only if it is open end-to-end |
| `phase_flow.py`, `leak_physics.py` | LSR 4370 rheology and film-flow relations |
| `cycle_leak.py` | leak transport over a complete working cycle (rotation / injection / retraction / rest) |
| `flow.py` | separate integration of the cut under static pressure |
| `check.py`, `rolling.py` | whole-element screening and the rolling 1 000-cycle cumulative alarm |
| `results.py`, `rplot.py`, `dpost.py` | result tables and figures |
| `geometry.py`, `post.py`, `plot.inp` | shared STEP parsing, post-processing and plot deck |
| `GF30_biso.py` | glass-filled variant check (`GF30/`) |

`plot.inp` and the remaining helper scripts (`dlife.py`, `extend.py`, `restore.py`,
`forcecheck.py`, …) are included as used. The raw result databases, `core.step` and the per-wear
ANSYS images are not committed — the companion data repository carries the reports and tables.
