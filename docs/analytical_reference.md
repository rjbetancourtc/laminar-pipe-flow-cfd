# Analytical Reference

## Kinematic viscosity

The kinematic viscosity is

```text
nu = mu / rho
   = 0.100 / 900
   = 1.111111e-4 m²/s
```

## Cross-sectional area and flow rate

For a circular section,

```text
A = pi D² / 4
  = 7.853981634e-3 m²
```

The flow rate corresponding to the prescribed mean velocity is

```text
Q = Um A
  = 7.853981634e-5 m³/s
```

## Reynolds number

```text
Re = rho Um D / mu
   = Um D / nu
   = 9
```

This is a strongly laminar internal-flow condition.

## Entrance length

The laminar hydrodynamic entrance length is estimated with the correlation of Durst et al. (2005):

```text
Le / D ≈ [0.619^1.6 + (0.0567 Re)^1.6]^(1/1.6)
```

which gives

```text
Le / D ≈ 0.873
Le ≈ 0.087 m
Le / L ≈ 0.17
```

The common estimate `Le / D ≈ 0.05 Re` neglects the constant term that dominates at low Reynolds number; at `Re = 9` it would give only 0.045 m.

Therefore, roughly the first 17 % of the pipe length is expected to be influenced by inlet-profile development. In the CFD solution the centerline velocity reaches 99 % of its fully developed value (`2 Um`) at `x ≈ 0.085 m` ([`../data/axial_velocity.csv`](../data/axial_velocity.csv)), consistent with this estimate. The pressure gradient is fitted over `0.25 m < x < 0.45 m`, well downstream of this region.

Reference: F. Durst, S. Ray, B. Ünsal, O. A. Bayoumi, "The Development Lengths of Laminar Pipe and Channel Flows", *Journal of Fluids Engineering* 127 (2005) 1154–1160.

## Fully developed velocity profile

For steady, fully developed laminar flow in a circular pipe,

```text
u_x(r) = 2 Um [1 - (r/R)²]
```

The centerline maximum is

```text
Umax = 2 Um = 0.020 m/s
```

## Fully developed pressure gradient

The Hagen–Poiseuille relation gives

```text
|dp/dx| = 32 mu Um / D²
        = 3.2 Pa/m
```

Over the complete pipe length,

```text
Delta p_HP = |dp/dx| L
           = 1.6 Pa
```

This `1.6 Pa` value assumes fully developed flow over the entire 0.5 m. The CFD problem starts from a uniform velocity profile, so the total CFD pressure drop is expected to include an additional entrance-region contribution.
