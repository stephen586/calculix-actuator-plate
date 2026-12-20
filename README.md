# Actuator plate sizing with CalculiX

Which of five stock plates can keep an overhanging actuator aligned without overloading any of its four compliant mounts? This study uses Gmsh, CalculiX and Python to test two independent load cases and check the result on three mesh levels.

**Revision B selects the 16 mm plate (1.90912 kg).** A deflection check alone would select 14 mm. During offset recovery, the rear positive-Y mount on that plate exceeds the specified combined pull and shear limit even though both components pass their separate limits.

| Thickness | Positioning displacement | Recovery displacement | Highest concurrent interaction | Decision |
|---|---:|---:|---:|---|
| 8 mm | 1.6202 mm | — | — | Exceeds 0.65 mm |
| 10 mm | 0.9849 mm | — | — | Exceeds 0.65 mm |
| 12 mm | 0.7017 mm | — | — | Exceeds 0.65 mm |
| 14 mm | 0.5569 mm | 0.4962 mm | 1.0666 | Exceeds 1.0 |
| 16 mm | 0.4753 mm | 0.4242 mm | 0.9077 | Passes |

A dash means the plate failed the positioning screen, so no recovery analysis was needed.

The retention check pairs tension and shear from the **same mount and load case**. Combining independent peaks would incorrectly reject the 16 mm plate. The [engineering review](task/references/steps.md) explains the force signs, independent estimates and mesh convergence, including the small reversal in rear-pad shear.

## Reproduce the study

Use Linux or Ubuntu on WSL. The verified setup uses CalculiX 2.23 on PATH, Gmsh 4.15.2 with its Python bindings, NumPy, SciPy and meshio. With micromamba installed, the following commands create a separate environment and run two coarse checks.

```bash
micromamba create -y -n plate-fea -c conda-forge python=3.12 calculix=2.23 numpy scipy meshio pip
micromamba run -n plate-fea python -m pip install gmsh==4.15.2
micromamba run -n plate-fea python check.py
```

To run the full suite from the repository root in that environment, use the following command.

```bash
micromamba run -n plate-fea python rehearse.py
```

The suite generates fresh input decks, reanalyses read-only copies, checks an equivalent submission and tests three modelling errors. Each run gets its own ignored directory. The reference generates 21 decks. Both the reference and the alternative passed all 36 local checks. The [receipts](evidence/receipts) record the individual checks and the [reference results](evidence/reference) contain each mesh level.

## Repository guide

- [Engineering request](task/agent/PROMPT.md) and [design schedule](task/environment/data/task/engineering_data.md)
- [STEP geometry and analysis guide](task/environment/data/task)
- [Reference solution and three controls](task/references)
- [Verifier and supplied reporting wrapper](task/verifier)
- [Independent plate estimate](checks/estimate.py) and [supplementary shear study](checks/shear.py)
- [Revision notes, verification cases and limitations](docs/revision-b.md)

This repository includes the complete worked solution and its evaluation materials. The project was developed with AI assistance. Loads, mount properties and acceptance limits are training assumptions. The linear static model does not certify equipment for installation.
