# Release review for the actuator mount, revision B

**Key judgement.** Preserve the concurrent tension and shear at each pad, because screening only for deflection admits a plate that fails retention and mixing independent peaks rejects one that passes.

## Recommendation and reasoning

Order **16 mm, 1.90912 kg** for this assumed schedule. The 8, 10 and 12 mm sizes exceed 0.65 mm under A. The remaining two clear the A displacement screen. At 14 mm both duties meet the separate component limits. B pulls the rear positive-Y pad down by 1315.228 N while imposing 277.394 N shear. The concurrent index is 1315.228/3000 + (277.394/350)² = 1.06655 and exceeds 1. At 16 mm this pair becomes 1312.567 N and 239.984 N, giving 0.90766. Mixing A's larger pull with B's greater shear at that pad gives 1.05341, a fictitious failure.

1. Read each STEP solid, verify its volume and dimensions and apply the three distributed stiffness components on the actual bottom pad areas. Use Gmsh and full C3D8I solids. Keep solver output out of the collected inputs.
2. Analyse A on all stock. Independently run B at every passing size. Use area-weighted forces on the upper rectangles and local springs of 400, 400 and 250 N/mm³ integrated against tributary area. Check the force and moment of the entire model at each level.
3. Recover maximum patch |Uz| and integration-point gauge stress. Sum the support forces per pad before taking norms. For the force on the plate, tension is max(0,−Rz). Compute I from a single duty at a time. Take absolute values only for the vertical component comparison. Apply every physical limit to the finest result.
4. A governs |Rz| for every pad at both detailed sizes. B governs rear V and rear I. A governs front V and front I. The greatest |Rz| for the selected size is 2349.81 N on either front pad in A. Its largest shear and interaction occur at RP in B. No claim of actual hardware adequacy is made.

## Independent analytical checks

The A moment at the STEP origin is (0,210000,0) N mm. The B moment is (−20000,175000+300t,−6000) N mm. Row-centre statics predict A row forces −3600 and +4800 N, shared equally. For B the front row carries (160000+300t)/40 N and the rear row carries 1000 N minus that value. A first roll split changes each positive-Y reaction by +250 N and its negative-Y partner by −250 N. Finite footprints resist moments too.

For A a simply supported beam with overhang gives U ≈ 0.3105 + 696/t³ mm at x = 180. Use 40 mm support spacing, 120 mm overhang to the patch centre, 5 mm further to its edge, EI = 210000·80t³/12, and two rows each 100000 N/mm. The constant term extends the row settlements to the patch edge. The bending term is P times [120³/3 + 120²·5/2 + 40·120·125/3] divided by EI. Surface bending at x = 70 is approximately 6·1200·105/(80t²) MPa. The corresponding B estimate is 6·(1000·105+300t)/(80t²), before direct stress and twisting. Mass is 190·80·t·7.85×10⁻⁶ kg.

| mm | kg | A beam U, mm | A bending, MPa |
|---:|---:|---:|---:|
| 8 | 0.954560 | 1.669875 | 147.6562 |
| 10 | 1.193200 | 1.006500 | 94.5000 |
| 12 | 1.431840 | 0.713278 | 65.6250 |
| 14 | 1.670480 | 0.564144 | 48.2143 |
| 16 | 1.909120 | 0.480422 | 36.9141 |

The independent estimates in the next table use a Reissner–Mindlin plate with a global Legendre polynomial Ritz approximation of degrees 14 by 8. With z measured from the midplane the fields are u+zα, v+zβ and w. Integrate membrane, curvature and transverse shear energies with plane stress, t³/12 bending inertia and shear factor 5/6. Integrate bed energy at z = −t/2 and traction work at +t/2 over the actual rectangles. Solve the stationary energy equations. Integrate minus bed stiffness times displacement for each reaction. The auxiliary author calculation checks/estimate.py uses no FE solution data. Its surface stress omits local 3D effects and is compared to an interior integration-point maximum only as a scale check. For series with monotonic shrinking differences, the order and fine-grid GCI follow the guide using r = 2. Calculate I before forming the envelope. U uses mm, S uses MPa and RZ and V use N. I is dimensionless.

## CalculiX evidence

The mesh divisions are 19×8×2, 38×16×4 and 76×32×8 with 304, 2432 and 19456 solids. Each study uses the same physical footprints on all three levels. The two GCI targets apply only to requested U and S. Reaction and interaction trends provide additional checks. The column Ritz is an independent approximation.

| Study | Measure | Coarse | Medium | Fine | p | Fine GCI % | Ritz |
|---|---|---:|---:|---:|---:|---:|---:|
| A8 | U | 1.572868 | 1.610035 | 1.620245 | 1.8640 | 0.29834 | 1.62505 |
| A10 | U | 0.9570484 | 0.9789325 | 0.984905 | 1.8735 | 0.28452 | 0.9879518 |
| A12 | U | 0.6811657 | 0.6973431 | 0.7017451 | 1.8777 | 0.29313 | 0.7038565 |
| A14 | U | 0.5397165 | 0.5532607 | 0.5569405 | 1.8800 | 0.30809 | 0.5584331 |
| A14 | S | 36.67596 | 42.66385 | 45.7424 | 0.9598 | 8.90198 | 48.93125 |
| A14 | RN_RZ | -1670.528 | -1732.602 | -1748.949 | 1.9249 | 0.41769 | -1754.403 |
| A14 | RN_V | 199.2211 | 199.7698 | 199.855 | 2.6871 | 0.00980 | 201.8517 |
| A14 | RN_I | 0.880835 | 0.9033133 | 0.9090403 | 1.9727 | 0.26924 | 0.9174059 |
| A14 | RP_RZ | -1670.528 | -1732.602 | -1748.949 | 1.9249 | 0.41769 | -1754.403 |
| A14 | RP_V | 199.2211 | 199.7698 | 199.855 | 2.6871 | 0.00980 | 201.8517 |
| A14 | RP_I | 0.880835 | 0.9033133 | 0.9090403 | 1.9727 | 0.26924 | 0.9174059 |
| A14 | FN_RZ | 2270.528 | 2332.601 | 2348.949 | 1.9249 | 0.31100 | 2354.403 |
| A14 | FN_V | 205.9112 | 207.0728 | 207.349 | 2.0722 | 0.05195 | 208.5432 |
| A14 | FN_I | 0.3461178 | 0.3500338 | 0.3509682 | 2.0672 | 0.10430 | 0.3550225 |
| A14 | FP_RZ | 2270.528 | 2332.602 | 2348.949 | 1.9249 | 0.31100 | 2354.403 |
| A14 | FP_V | 205.9112 | 207.0728 | 207.349 | 2.0722 | 0.05195 | 208.5432 |
| A14 | FP_I | 0.3461178 | 0.3500338 | 0.3509682 | 2.0672 | 0.10430 | 0.3550225 |
| A16 | U | 0.4598643 | 0.4720124 | 0.4753108 | 1.8809 | 0.32330 | 0.4763446 |
| A16 | S | 28.06073 | 32.66645 | 35.00344 | 0.9788 | 8.59671 | 37.40508 |
| A16 | RN_RZ | -1672.417 | -1733.709 | -1749.81 | 1.9285 | 0.40983 | -1755.212 |
| A16 | RN_V | 153.8629 | 154.0409 | 154.0284 | reversal | see below | 155.6916 |
| A16 | RN_I | 0.7507276 | 0.7716058 | 0.7769416 | 1.9682 | 0.29471 | 0.7829473 |
| A16 | RP_RZ | -1672.417 | -1733.709 | -1749.81 | 1.9285 | 0.40983 | -1755.212 |
| A16 | RP_V | 153.8629 | 154.0409 | 154.0284 | reversal | see below | 155.6916 |
| A16 | RP_I | 0.7507276 | 0.7716058 | 0.7769416 | 1.9682 | 0.29471 | 0.7829473 |
| A16 | FN_RZ | 2272.416 | 2333.709 | 2349.81 | 1.9285 | 0.30519 | 2355.212 |
| A16 | FN_V | 159.4246 | 160.1165 | 160.2611 | 2.2593 | 0.02977 | 161.0486 |
| A16 | FN_I | 0.2074791 | 0.2092841 | 0.2096622 | 2.2555 | 0.05970 | 0.2117278 |
| A16 | FP_RZ | 2272.416 | 2333.709 | 2349.81 | 1.9285 | 0.30519 | 2355.212 |
| A16 | FP_V | 159.4246 | 160.1165 | 160.2611 | 2.2593 | 0.02977 | 161.0486 |
| A16 | FP_I | 0.2074791 | 0.2092841 | 0.2096622 | 2.2555 | 0.05970 | 0.2117278 |
| B14 | U | 0.4806308 | 0.4928434 | 0.4961732 | 1.8749 | 0.31446 | 0.4974828 |
| B14 | S | 33.11267 | 38.21147 | 40.92461 | 0.9102 | 9.42464 | 43.84804 |
| B14 | RN_RZ | -1627.999 | -1686.715 | -1702.118 | 1.9306 | 0.40226 | -1707.035 |
| B14 | RN_V | 218.0856 | 218.3115 | 218.375 | 1.8323 | 0.01418 | 219.526 |
| B14 | RN_I | 0.9309218 | 0.9512989 | 0.9566594 | 1.9265 | 0.25003 | 0.962413 |
| B14 | RP_RZ | -1254.748 | -1302.572 | -1315.228 | 1.9179 | 0.43287 | -1319.685 |
| B14 | RP_V | 275.7249 | 277.1037 | 277.3943 | 2.2462 | 0.03497 | 279.2908 |
| B14 | RP_I | 1.038855 | 1.061019 | 1.066553 | 2.0018 | 0.21585 | 1.076657 |
| B14 | FN_RZ | 1684.431 | 1730.426 | 1742.512 | 1.9282 | 0.30900 | 1746.362 |
| B14 | FN_V | 148.106 | 150.8559 | 151.586 | 1.9133 | 0.21758 | 151.7925 |
| B14 | FN_I | 0.1790645 | 0.1857756 | 0.187578 | 1.8966 | 0.44102 | 0.1880896 |
| B14 | FP_RZ | 2198.316 | 2258.861 | 2274.834 | 1.9224 | 0.31454 | 2280.357 |
| B14 | FP_V | 79.27602 | 79.21823 | 79.1996 | 1.6329 | 0.01400 | 80.71082 |
| B14 | FP_I | 0.05130357 | 0.0512288 | 0.0512047 | 1.6336 | 0.02798 | 0.05317744 |
| B16 | U | 0.4102727 | 0.4212224 | 0.4241999 | 1.8787 | 0.32769 | 0.4251082 |
| B16 | S | 25.46383 | 29.35121 | 31.4202 | 0.9099 | 9.36557 | 33.61401 |
| B16 | RN_RZ | -1647.058 | -1705.571 | -1720.9 | 1.9324 | 0.39526 | -1725.854 |
| B16 | RN_V | 179.6294 | 179.5291 | 179.4968 | 1.6311 | 0.01075 | 180.2548 |
| B16 | RN_I | 0.8124212 | 0.8316314 | 0.8366463 | 1.9376 | 0.26470 | 0.8405238 |
| B16 | RP_RZ | -1253.018 | -1300.145 | -1312.567 | 1.9236 | 0.42346 | -1316.935 |
| B16 | RP_V | 238.6335 | 239.7562 | 239.9841 | 2.3002 | 0.03025 | 241.6525 |
| B16 | RP_I | 0.8825374 | 0.9026307 | 0.9076642 | 1.9971 | 0.23168 | 0.91568 |
| B16 | FN_RZ | 1703.248 | 1749.055 | 1761.075 | 1.9301 | 0.30353 | 1764.95 |
| B16 | FN_V | 115.8379 | 118.2187 | 118.8481 | 1.9193 | 0.23794 | 118.5802 |
| B16 | FN_I | 0.1095381 | 0.114087 | 0.1153051 | 1.9008 | 0.48295 | 0.1147857 |
| B16 | FP_RZ | 2196.828 | 2256.661 | 2272.393 | 1.9272 | 0.30870 | 2277.84 |
| B16 | FP_V | 37.34047 | 36.95469 | 36.83683 | 1.7106 | 0.17596 | 38.28519 |
| B16 | FP_I | 0.01138213 | 0.01114816 | 0.01107716 | 1.7204 | 0.34906 | 0.01196535 |

The A16 rear V series reverses by 0.01248 N. A reviewer-only check with 3, 4 and 5 times the original divisions gave 154.03784, 154.02842 and 154.02102 N per rear pad. An unequal-ratio power fit gives no stable positive observed order. No observed-order GCI is claimed for these two reactions. As a conservative sensitivity calculation, assuming p = 1 and safety factor 3 gives 300·|154.02102−154.02842|/[154.02102·(5/4−1)] = 0.0576% on that last pair. The auxiliary meshes do not replace the reported factor-4 analysis. This is a diagnostic outside the two mandatory GCI criteria. The rear shear in B is larger than in A and the A16 rear interaction itself has a monotonic shrinking sequence. Neither of the rear A16 shear trends determines rejection. The closest requested stress convergence figure is B14 at 9.425%, so retaining the full fine-grid strip matters.

## Scoring and common mistakes

Use the rerun values to recompute each decision. The fixed detailed rows reflect the two A survivors of the independent reference sweep. A study with missing evidence cannot be replaced by its neighbour. Each reported family must also match material, full plate, actuation and elastic bed properties, static step, refinement and equilibrium. The two B setup checks isolate the footprint and support errors. A single bad answer line affects the associated check, while loss of a supporting study affects its dependants.

- A control (naive_a) treats both B fixtures as locked and extracts forces at the fixed nodes. It loses the two B support checks and downstream results. Its B loads remain correct.
- B control (naive_b) places the offset service load at y = 0. It loses both B load checks and dependent results. Its supports remain correct.
- C control (naive_c) computes the correct studies and governing duty labels but substitutes independent peak pull and peak shear into the interaction calculation. It loses both interaction results, selection and mass. It reports NONE and NA.
- The controls preserve unrelated evidence. The table names every check that fails for each. A dash means all three controls retain the item. The listed local rewards are weighted over 66 points.

| Check | Requirement | Points | Failing controls |
|---|---|---:|---|
| `A_t08_U` | A patch motion for this stock size | 2 | — |
| `A_t10_U` | A patch motion for this stock size | 2 | — |
| `A_t12_U` | A patch motion for this stock size | 2 | — |
| `A_t14_U` | A patch motion for this stock size | 2 | — |
| `A_t16_U` | A patch motion for this stock size | 2 | — |
| `sweep_GCI` | All five A displacement GCIs and their 1% target | 2 | — |
| `A_t14_stress` | Full gauge S and GCI within 10% target | 2 | — |
| `A_t14_RZ` | All four signed pad reactions | 2 | — |
| `A_t14_V` | Four shear magnitudes after vector summation | 2 | — |
| `B_t14_load` | Load direction, magnitude and distribution on every mesh | 1 | B |
| `B_t14_supports` | Distributed compliance at all three levels | 2 | A |
| `B_t14_U` | Peak load patch motion | 2 | A, B |
| `B_t14_GCI_U` | Reported displacement GCI and 1% target | 1 | A, B |
| `B_t14_stress` | Full gauge S and GCI within 10% target | 2 | A, B |
| `B_t14_RZ` | All four signed pad reactions | 2 | A, B |
| `B_t14_V` | Four shear magnitudes after vector summation | 2 | A, B |
| `t14_governing_RZ` | All four governing cases for RZ | 1 | A, B |
| `t14_governing_V` | All four governing cases for V | 1 | A, B |
| `t14_governing_I` | All four governing cases for I | 1 | A, B |
| `t14_interaction` | All four concurrent interaction envelopes | 3 | A, B, C |
| `A_t16_stress` | Full gauge S and GCI within 10% target | 2 | — |
| `A_t16_RZ` | All four signed pad reactions | 2 | — |
| `A_t16_V` | Four shear magnitudes after vector summation | 2 | — |
| `B_t16_load` | Load direction, magnitude and distribution on every mesh | 1 | B |
| `B_t16_supports` | Distributed compliance at all three levels | 2 | A |
| `B_t16_U` | Peak load patch motion | 2 | A, B |
| `B_t16_GCI_U` | Reported displacement GCI and 1% target | 1 | A, B |
| `B_t16_stress` | Full gauge S and GCI within 10% target | 2 | A, B |
| `B_t16_RZ` | All four signed pad reactions | 2 | A, B |
| `B_t16_V` | Four shear magnitudes after vector summation | 2 | A, B |
| `t16_governing_RZ` | All four governing cases for RZ | 1 | A, B |
| `t16_governing_V` | All four governing cases for V | 1 | A, B |
| `t16_governing_I` | All four governing cases for I | 1 | A, B |
| `t16_interaction` | All four concurrent interaction envelopes | 3 | A, B, C |
| `selection` | Lightest qualifying size with exclusions from converged analyses | 5 | A, B, C |
| `mass` | Mass of the demonstrated lightest qualifying size | 1 | A, B, C |

| Local run | Reward | Checks passed |
|---|---:|---:|
| gold | 1.000000 | 36/36 |
| naive_a | 0.393939 | 14/36 |
| naive_b | 0.424242 | 14/36 |
| naive_c | 0.818182 | 32/36 |
| equivalent | 1.000000 | 36/36 |

The equivalent run changes submitted units, answer notation, pressure loading, spring representations, named sets and includes. Empty answers, missing answers, and a numerically correct text file with no decks score zero. Local measurements do not establish platform acceptance.
