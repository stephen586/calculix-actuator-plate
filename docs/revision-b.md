# Revision B engineering notes

## Why the plate selection changed

The original schedule checked vertical reaction and shear separately. Both the 14 mm and 16 mm plates met those limits. Revision B also checks whether each mount can resist the pull and shear that act on it together. This interaction is an assumption of the exercise. The [design schedule](../task/environment/data/task/engineering_data.md) defines the load cases and sign convention.

For the rear mount on the positive-Y side, the offset recovery case gives the following fine-grid results.

| Thickness | Tensile demand | Shear | Interaction | Limit |
|---|---:|---:|---:|---:|
| 14 mm | 1,315.23 N | 277.39 N | 1.0666 | 1.0 |
| 16 mm | 1,312.57 N | 239.98 N | 0.9077 | 1.0 |

The extra thickness reduces shear substantially while the pull changes very little. Combining the positioning pull with the recovery shear would count forces that never occur together. See the [engineering review](../task/references/steps.md) for the derivation, independent checks and convergence tables.

## Reproducing the checks

From the repository root in the [documented environment](../README.md#reproduce-the-study), run `python check.py` for a quick check. It verifies file digests, imports the five STEP solids, checks their dimensions and volumes, and solves the two coarse recovery cases. Run `python rehearse.py` for the full comparison. The latter uses a fresh `recheck-*` folder and requires more time and disk space.

| Test | What it exercises |
|---|---|
| Reference | Generates 21 decks across seven case and thickness combinations and three mesh levels. |
| Equivalent submission | Uses alternative load and spring representations, relative includes, and changed units. |
| Three individual mistakes | Tests the support model, the location of the recovery load and the interaction calculation. |
| Missing evidence | Tests an empty answer, a missing answer and a numerical answer without its decks. |

The [receipts](../evidence/receipts) include rewards, failed checks and local timings. Solver processes ran single-threaded. Timings vary with the host and its workload. The separate mesh checks exercise individual models. Only the reference and the equivalent submission are intended to pass all 36 checks.

## Scope

The verifier covers the straight-edged conforming solids and stationary elastic beds in the [analysis guide](../task/environment/data/task/analysis_guide.md). Shells, curved midside geometry, arbitrary coupling constraints and nonconforming patch boundaries need equivalent solid inputs for replay. The mesh studies use approximately constant refinement ratios. The engineering review discusses the small reversal in rear-pad shear at 16 mm under positioning and the extra refinement used to investigate it.

Changes to the geometry, stiffnesses, loads or limits require a fresh study. The calculations describe a simulated exercise only.
