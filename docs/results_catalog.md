# Results and Data Catalog

## Consolidated data

### `data/benchmark_summary.csv`

Principal geometric, physical, mesh, convergence, conservation, pressure, and velocity metrics.

### `data/convergence_history.csv`

Iteration-by-iteration residual and continuity history reconstructed from the solver log. It contains the initial residuals for `Ux`, `Uy`, `Uz`, and the first pressure correction, plus final velocity residuals, continuity errors, and execution time.

### `data/mesh_iteration_history.csv`

Statistics of the superseded tetrahedral/prism meshes, kept for reference.

### `data/mesh_independence.csv`

Cells, iterations, developed gradient and errors for the three structured meshes.

### `data/grid_convergence.csv`

Observed order, Richardson-extrapolated gradient and GCI.

### `data/boundary_patches.csv`

Face counts and starting-face indices for `inlet`, `outlet`, and `walls`.

### `data/flow_balance.csv`

Signed and magnitude-based inlet/outlet volumetric flow rates, conservation error, and mass flow rate.

## Profile data

### `data/axial_pressure.csv`

Columns:

```text
x_m,p_kinematic_m2_s2,p_physical_Pa
```

### `data/axial_velocity.csv`

Columns:

```text
x_m,U_mag_m_s,Ux_m_s,Uy_m_s,Uz_m_s
```

### `data/radial_velocity_x045.csv`

Radial velocity profile at `x = 0.45 m` with columns

```text
r_m,U_mag_m_s,Ux_m_s,Uy_m_s,Uz_m_s
```

## Figures

The `figures/` directory includes:
- velocity vectors;
- streamlines;
- longitudinal velocity and pressure views;
- downstream cross-sectional velocity field;
- radial velocity validation plot;
- axial pressure validation plot;
- axial velocity development;
- solver residual history;
- continuity history;
- mesh sections and mesh independence;
- evolution and quality of the superseded tetrahedral/prism meshes.

All current data and figures are produced by `scripts/postprocess.py`, except the two superseded-mesh figures and `mesh_iteration_history.csv`.
