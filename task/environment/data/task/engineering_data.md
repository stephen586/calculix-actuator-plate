# Actuator base plate | Design schedule, revision B

## Purpose and source of the loads

This is a simulated procurement exercise. The sizing basis is a stipulated equivalent-static force schedule at the actuator shoe. It represents the actuator and carriage together during normal positioning (A) and an offset recovery operation (B). The stated maxima are simultaneous within each duty. The duties never occur together. The numbers are project assumptions for this exercise and carry no claim of field measurement, code approval or vendor certification. Use the supplied service values directly. Exclude gravity, preload, contact, inertia and additional load factors.

## Stock and material

The supplied solids bracket_t08.step, bracket_t10.step, bracket_t12.step, bracket_t14.step and bracket_t16.step have the same 190 mm by 80 mm plan. Thickness t is 8, 10, 12, 14 or 16 mm respectively. In STEP coordinates x runs from 0 to 190 mm, y from −40 to 40 mm and z from 0 to t. The mounting interfaces lie on the underside. The actuator bears on the upper face.

Use homogeneous isotropic steel with E = 210000 MPa, Poisson ratio 0.30 and mass density 7850 kg/m^3. Minimise steel plate mass. Ignore the mass of the mounts.

## Base interface

The base is stationary. Each pad below is a 200 mm² bonded linear elastic bed at z = 0. Its total translational stiffness in global X, Y and Z is 80000, 80000 and 50000 N/mm respectively, distributed uniformly over its area. Each point responds locally to its displacement in each direction. The bed can pull or push. No other plate restraint applies. Each pad has independent limits.

| Pad | x, mm | y, mm |
|---|---|---|
| RN, rear negative Y | 10 to 20 | −30 to −10 |
| RP, rear positive Y | 10 to 20 | 10 to 30 |
| FN, front negative Y | 50 to 60 | −30 to −10 |
| FP, front positive Y | 50 to 60 | 10 to 30 |

## Actuator shoe at z = t

Apply each total uniformly over its own 10 mm by 20 mm rectangle in the undeformed global frame. There is no separately applied couple.

| Duty | x, mm | y, mm | Fx, N | Fy, N | Fz, N |
|---|---|---|---:|---:|---:|
| A, positioning | 170 to 180 | −10 to 10 | 0 | 0 | −1200 |
| B, recovery | 170 to 180 | 10 to 30 | +300 | 0 | −1000 |

## Acceptance under each duty

- Peak absolute vertical motion of the loaded footprint must be at most 0.65 mm.
- Maximum integration-point von Mises stress in 70 ≤ x ≤ 150 mm across the full width and thickness must be at most 150 MPa.
- At each pad, R is the total support force **on the plate**. Require |Rz| ≤ 3000 N and V = sqrt(Rx² + Ry²) ≤ 350 N.
- The exercise's retention specification also requires I = T/(3000 N) + [V/(350 N)]² ≤ 1 for each pad under each duty. T is the tensile demand on the hold-down. The hold-down resists separation when the pad pulls the plate towards the base. A pad pushing the plate upwards has T = 0. Use concurrent loads on that pad. This stipulated interaction is specific to this design exercise.

Apply the limits inclusively to the fine-grid results. Require a fine-grid GCI of at most 1% on displacement and 10% on the gauge stress wherever each is requested. See the analysis guide for the screen and evidence.

This exercise does not qualify hardware for service. Hardware strength, lift-off, slip, fatigue, contact and local fastening stresses outside the gauge are outside scope.
