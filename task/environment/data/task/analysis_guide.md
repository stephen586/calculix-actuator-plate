# Plate review | Analysis guide, revision B

## Evidence for the order

Evaluate case A peak displacement on every stock thickness. Eliminate a size as soon as that displacement exceeds 0.65 mm with the required convergence. For **every** stock size passing this screen, provide complete A and B studies, even if another check subsequently fails. Apply the schedule in engineering_data.md. Numerical nonconvergence cannot eliminate a size. Resolve it before deciding. Give the lightest qualifying thickness and its mass. Use only the specified stock.

For each required study create /app/fea/C/tNN/coarse.inp, medium.inp and fine.inp. Replace C by A or B, and NN by the stock thickness in mm with two digits (08 through 16). One independent linear static step per root deck. Each result needs its own deck family. Share includes through relative *INCLUDE, INPUT=... paths resolved from the including file, all beneath /app/fea/. Use the STEP coordinates in global XYZ. Use comma-separated CalculiX input, named sets or labels. Consistent unit systems are permitted. Put a comment like ** UNITS m kN in a deck when changing from mm and N. Supported length units are mm, cm, m, in and force units N, kN, lbf. Convert every property consistently.

## Physical model and reproducible evidence

This comparison uses full three-dimensional through-thickness gauge stresses and the response of each distributed elastic footprint. Supply the uncondensed solid model so the complete stress strip and the individual interface forces can be reproduced. The overhang, one-sided fixtures and offset duty require a full plate. No shell stress reconstruction, tied rigid pad, isolated point mount or extra restraints on the plate. An alternative engineering calculation may support the decision, but submit an equivalent solid deck for the specified measurements.

- The flat-sided STEP plate admits conforming, straight-edged solids with shared face nodes and midside nodes at edge midpoints. Use C3D4, C3D10, C3D8, C3D8I, C3D8R, C3D20 or C3D20R. Structured, graded and unstructured meshes are supported. Resolve the boundaries of the five active rectangles with element faces, so averaging across the boundary cannot put an interface outside its footprint. No mesh planes are required at the gauge limits. Include each solid once with its isotropic elastic section. Use the specified E and Poisson ratio to relative tolerance 0.001%. Density is used for mass only.
- Keep the four beds locally compliant. Use linear SPRING1, SPRING2 with a stationary ground endpoint, or axis-directed SPRINGA to fixed ground. Equivalent parallel springs may be summed. Use nonnegative tributary-area lumping at the surface nodes. Preserve each translational stiffness to 0.001% with no cross-stiffness. Do not impose rigid kinematics on the loaded patch or the beds. For solver representations involving constraint equations or other element formulations, provide an equivalent uncoupled deck in the above forms for reanalysis.
- Use surface pressure on the actual loaded faces (*DLOAD with Pn, or P on a named facial surface), consistent nodal tractions, or their combination. Retain all force components. Preserve total force within 0.01 N and moment about the STEP origin within 1 N mm. Preserve zero components without cancelling spurious forces. Use only active surface nodes. A single resultant at the centroid cannot establish uniform loading.
- For each nonzero load or foundation component use the physical face areas. Accepted distributions include integrated face shape weights, normalised squared shape weights or positive subarea lumping. On a six-node triangle a positive rule gives area fractions 1/12 at each corner and 1/4 at each midside. On a rectangular eight-node face an example is 1/12 at each corner and 1/6 at each midside. An exact pressure may give signed equivalent corner loads. Keep at least six significant figures. Other positive lumpings are compared to the nearest positive rule, allowing absolute share differences summing to 0.12, at most 45% locally, changes below 0.003 for first moments and 0.018 for second and mixed moments. Coordinates for those checks are centred and divided by the patch half dimensions. Integrated or tabulated rule matches within 0.0001 in summed absolute share difference also qualify. Global resultants must still agree.
- Use standard mechanical input cards only. Define nodes, connectivity, sets, surfaces, sections, springs, elastic material, any fixed ground nodes, loads and one *STATIC step directly. No external routines, load histories, transforms, prescribed plate motions or geometric nonlinearity. On the rerun only the output requests are replaced with the required global text U and S requests. Reserve names containing QPLATENSET and QPLATEELSET for these requests. Keep reaction residuals below 0.02 N and 2 N mm in norm, summing at the actual interface node coordinates. An incomplete region, inconsistent mesh study, solver failure or failed model check invalidates the associated response evidence.

## Measurements and convergence

U is the peak absolute global Z displacement over all nodes of the loaded face patch including its perimeter. S is the maximum integration-point von Mises stress in the full gauge volume, both sides of the midplane. Include every integration point with global x in [70,150] mm, even in cells crossing those planes. Do not smooth or extrapolate stresses. For each pad sum the support force components on the plate before computing V. Report signed RZ. For each pad identify the duty giving the largest |RZ|, V and I separately. Give the envelope I of that pad. Use TIE when the two demands differ by at most 0.1 N or 0.0001 in I.

Use three systematically refined meshes in each study preserving the element family, local refinement pattern, footprints and all physical data. Refine in all three directions. The effective linear ratio is the cube root of successive solid element count ratios (exclude springs). Use a common r > 1. For unstructured counts the two ratios may differ by up to 3% relative to the fine-pair ratio. In that case take their geometric mean for r in both equations as an equal-ratio estimate. With successive values c, m and f use

    p = ln((c-m)/(m-f)) / ln(r)
    GCI percent = 125 abs((f-m)/f) / (r^p - 1)

Require finite nonzero f and monotonic shrinking differences for every requested GCI. Refine further if necessary and submit the final usable triple. The targets apply to U on every study and S on detailed studies. Inspect the reaction trends as well. Physical limits apply to fine-grid results.

## /app/answer.txt

Use one labelled line per result. Colons and equals signs are accepted. Labels are case insensitive. Use RN, RP, FN or FP for PAD. The following patterns use NN and C as above.

    SELECTED: <mm> mm
    MASS: <kg> kg
    A_tNN_U: <value> mm
    A_tNN_GCI_U: <value> %

For each size passing the A displacement screen also provide

    B_tNN_U: <value> mm
    B_tNN_GCI_U: <value> %
    C_tNN_S: <value> MPa
    C_tNN_GCI_S: <value> %
    C_tNN_PAD_RZ: <value> N
    C_tNN_PAD_V: <value> N
    GOV_tNN_PAD_RZ: <A or B or TIE>
    GOV_tNN_PAD_V: <A or B or TIE>
    I_tNN_PAD: <dimensionless maximum>
    GOV_tNN_PAD_I: <A or B or TIE>

Give every C line for each duty and every PAD line for each pad. Use SELECTED: NONE and MASS: NA if nothing qualifies. Avoid duplicate labels. Scientific notation and common unit conversions are accepted. Bare numbers default to the indicated units. GCI is in percent.

The selected stock identifier must resolve within 0.001 mm after conversion. Report U, S, RZ, V, mass and I within 0.5% of the rerun or the corresponding absolute rounding allowance, whichever is greater. Absolute allowances are 0.0001 mm, 0.01 MPa, 0.1 N, 0.1 N, 0.0001 kg and 0.0001 respectively. Allow 0.03 percentage point for GCI. Release decisions use the rerun values without display rounding. Each governing comparison uses both duties. Both final order and mass require complete qualifying and exclusion evidence.
