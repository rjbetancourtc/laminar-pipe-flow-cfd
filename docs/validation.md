# CFD Validation

## Solver convergence

The steady SIMPLE solution converged in 530 iterations on the finest mesh (n = 18).

At the final iteration, the initial equation residuals were approximately

```text
Ux : 4.3326e-09
Uy : 9.8291e-09
Uz : 9.8363e-09
p  : 9.2067e-10
```

The final continuity errors were

```text
local      = 2.4834e-12
global     = 5.8533e-13
cumulative = -5.0283e-08
```

The full iteration history is available in [`../data/convergence_history.csv`](../data/convergence_history.csv).

## Conservation

The boundary fluxes are

```text
Qin  = -7.844016847280e-5 m³/s
Qout = +7.844016847510e-5 m³/s
```

The opposite signs follow the outward-normal convention on the two boundary patches. Comparing magnitudes gives a mass-conservation error of approximately

```text
2.94e-9 %
```

The corresponding mass flow rate is approximately

```text
mdot = 0.0705962 kg/s
```

## Flow rate versus exact circular area

The exact geometric flow rate from the prescribed mean velocity is

```text
Q_exact = 7.853981634e-5 m³/s
```

The CFD flux is about `0.1269 %` lower. This small difference is consistent with the faceted representation of the circular boundary in the volume mesh.

## Velocity validation

The centerline velocity at `x = 0.45 m` is

```text
Umax_CFD = 0.0199867 m/s
```

The fully developed analytical value is

```text
Umax_HP = 0.0200000 m/s
```

so the CFD result differs by approximately `-0.07 %` and

```text
Umax_CFD / Um = 1.9987
```

which is very close to the theoretical value of 2.

The radial profile at `x = 0.45 m` is included in [`../data/radial_velocity_x045.csv`](../data/radial_velocity_x045.csv).

## Pressure validation

The total inlet-to-outlet pressure drop is

```text
Delta p_CFD,total = 1.8079 Pa
```

The fully developed Hagen–Poiseuille value over 0.5 m is

```text
Delta p_HP = 1.60000 Pa
```

The CFD total is about `13.0 %` higher because the numerical problem includes a hydrodynamic entrance region created by the uniform inlet profile. This total is taken from the area-averaged inlet pressure, which is singular at the inlet rim and therefore depends on the size of the first axial cells; the developed gradient is the quantity used for validation.

A linear fit over `0.25 m < x < 0.45 m` gives

```text
|dp/dx|_CFD = 3.2063 Pa/m
```

compared with

```text
|dp/dx|_HP = 3.2000 Pa/m
```

for a difference of about `+0.20 %` in the developed region.

## Mesh independence

| n | Cells | SIMPLE iterations | dp/dx [Pa/m] | Error vs 3.2 Pa/m | Velocity L2 error |
|---:|---:|---:|---:|---:|---:|
| 8 | 12,800 | 146 | 3.2235 | +0.73 % | 0.99 % |
| 12 | 43,200 | 260 | 3.2119 | +0.37 % | 0.44 % |
| 18 | 145,800 | 530 | 3.2063 | +0.20 % | 0.19 % |

Refinement ratio 1.5, gradient fitted over 0.25 m < x < 0.45 m. Observed order **1.78**, Richardson-extrapolated gradient **3.2011 Pa/m**, fine-grid GCI **0.21 %** (safety factor 1.25).

## Overall interpretation

The benchmark exhibits the expected low-Reynolds-number behavior:

- excellent inlet/outlet flow balance;
- a developing profile downstream of the uniform inlet;
- downstream velocity approaching the parabolic Hagen–Poiseuille profile;
- centerline velocity approaching `2 Um`;
- approximately linear pressure decay downstream;
- developed pressure gradient close to the analytical reference.
