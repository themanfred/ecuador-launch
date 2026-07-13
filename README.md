# The equator is not a business plan

*Does it make sense to launch rockets from Ecuador? A reproducible answer, and the open-source simulator that backs it.*

**Repository:** <https://github.com/themanfred/ecuador-launch> · **License:** MIT ·
*Leer en español: [README.es.md](README.es.md)*

---
<img width="1672" height="941" alt="ChatGPT Image Jul 12, 2026, 11_06_44 PM" src="https://github.com/user-attachments/assets/c0800386-8174-4adb-a97e-43d810724a87" />

This repository is a piece of research and the simulator built to check it. The
research asks a plain question — Ecuador sits on the equator, the best latitude
on Earth for launching rockets, so should it build a spaceport? — and answers it
not with opinion but with the equations of a rocket climbing away from a rotating
planet, pointed at the real map of the South American coast.

## Start here: the essay

**→ [The equator is not a business plan](docs/blog/ecuador_spaceport_aeon.md)** — the
main output of this project, written in plain language for a general reader.

Or read the [**Medium article**](https://medium.com/@tfreundp/the-equator-is-not-a-business-plan-486c5f996b79?postPublishedType=repub)

In one paragraph: the equatorial advantage is real, worth about five per cent of a
launch's energy, and that five per cent is at once a fortune and almost nothing
depending on which way you point the rocket. Launched *east* — the direction that
collects the prize — Ecuador's rockets would cross the Andes, the Amazon and three
neighbouring countries while still low and fully fuelled, which no range-safety
authority would license. The one direction Ecuador can actually use, *south* to
sun-synchronous orbit, is exactly where the equatorial advantage is worth nothing.
And a Monte Carlo analysis turns up the finding no qualitative study had put a
number to: the one viable southward corridor is clean on average but pinched in the
tail, where under-performing first stages fall short against a westward bulge of the
Peruvian coast at Talara. Every number and figure in the essay regenerates from a
command in this repository — see [Reproduce the essay](#reproduce-the-essay).

## What's in this repository

| Path | What it is |
|---|---|
| [`docs/blog/`](docs/blog/) | **The essay** and its figures — the headline research output |
| [`src/eqls/`](src/eqls/) | **EQLS**, the 3-DOF launch simulator (library + `eqls` CLI) |
| [`docs/paper/`](docs/paper/) | The academic preprint (LaTeX + PDF) for a technical audience |
| [`configs/`](configs/) | Every scenario as YAML — sites, vehicles, missions, campaigns |
| [`scripts/`](scripts/) | Reproduce the corridor sweep and the essay figures |
| [`tests/`](tests/) | 95-test suite (unit, integration, regression, validation) |
| `Prefactibilidad_Lanzamientos_Orbitales_Ecuador.docx` | The prefeasibility study — the regulatory, economic and environmental groundwork the essay summarises |

## How the simulator works

EQLS models the rocket as a single point with mass — position, velocity, and a fuel
gauge — flown over a rotating Earth with realistic gravity (point-mass + J2, the
equatorial bulge that tugs orbits sideways), the US Standard Atmosphere 1976, and
engines whose thrust responds to ambient pressure. Integration is DOP853 at
`rtol = atol = 1e-9` with explicit terminal events at every flight discontinuity
(staging, fairing jettison, cutoff, impact).

It is **three-degrees-of-freedom** by design: it captures energy, losses, and
trajectory geometry — the things a siting decision turns on — and deliberately does
**not** model moment-to-moment steering, because that is where an operational
guidance tool begins and an open project has no business building one. Concretely:
no 6-DOF, no closed-loop control, published impact traces quantised to ≥ 0.1°, and
dispersions released only as aggregated ellipses. These limits are enforced in code.

From that core it produces: decomposed Δv budgets (gravity / aero / steering losses
+ Earth-rotation contribution, with a numerical closure check); maximum payload per
site × azimuth × orbit; instantaneous-impact-point traces and GREEN/AMBER/RED
corridor verdicts against Natural Earth coastlines and populated places; Latin-
hypercube Monte Carlo dispersion campaigns with 1/2/3-σ stage-drop ellipses; and a
preliminary ERA5 launch-window comparison.

## Install

```bash
conda env create -f environment.yml
conda activate eqls
pip install -e .
# or, minimal:
pip install -e ".[io,viz,geo,cli,dev]"
```

## Reproduce the essay

Every claim in the essay maps to a command. All runs freeze their config, seed, and
provenance under `experiments/`.

```bash
# 1. Trust, then verify — the validation gates (must pass before any campaign)
eqls validate --gates all
#    C0.1 analytic orbit (2.3e-11), C0.2 Electron SSO (1.5%), C0.3 Falcon 9 LEO (0.6%)

# 2. The three payload numbers (475 / 474 / 254 kg)
eqls run configs/missions/s7_eq500.yaml      # east, offshore platform  -> ~475 kg class
eqls compare --sites s7 --sites kourou --orbit eq500   # S7 vs Kourou: the ~0.3% gap
eqls run configs/missions/s1_sso500.yaml     # south to SSO from Santa Elena -> 254 kg

# 3. The southward corridor and the Talara tail (Monte Carlo, N=2000/azimuth)
python scripts/run_corridor_sweep.py 185 200   # full sweep (long; ~1.5 h on a laptop)
python scripts/merge_corridor_sweep.py         # consolidate into one verdict table

# 4. Regenerate the essay's four figures, then rebuild the essay page
python scripts/render_essay_figures.py         # -> docs/blog/figures/*.png
python scripts/build_essay_html.py essay.html  # self-contained HTML with figures inlined

# 5. Look at any single flight
eqls visualize <run_id> --mode 3d       # 3-D ascent around the Earth
eqls visualize <run_id> --mode profile  # altitude / velocity / mass / q / accel / Mach
eqls visualize <run_id> --mode dv       # the delta-v budget
```

Run `pytest -m "not slow" -q` for the fast test suite.

## Validation gates (C0)

Scientific campaigns C1–C5 must not run until the C0 gates pass — the software
enforces this, and the full failure history (two gates failed before they passed,
and why) is written up in [`docs/validation.md`](docs/validation.md):

1. **C0.1** — analytic circular orbit at 500 km (v = 7 612.6 m/s, T = 5 677 s) to
   < 1e-6 relative error. Automated in CI.
2. **C0.2 / C0.3** — reproduce publicly documented Electron (SSO) and Falcon 9 (LEO)
   ascents within 5 % on time-to-cutoff and insertion velocity.

## Data and reproducibility

Geodata (Natural Earth coastlines and populated places) and ERA5 climate data are
**not** bundled; [`data/VERSIONS.md`](data/VERSIONS.md) pins the exact versions by
SHA-256 and gives download instructions. Never commit CDS/Copernicus credentials.

Every reported value is labelled `[D]` (published data), `[E]` (computed estimate),
or `[ASSUMPTION]` (modelling assumption). Design decisions and every discrepancy with
the source study are logged in [`docs/decisions.md`](docs/decisions.md).

## Author and license

By **Thomas Freund**. MIT license — see [LICENSE](LICENSE). The simulator, the
essay, the preprint, and the prefeasibility study are released together so that
every claim can be traced to the physics and the data behind it.
