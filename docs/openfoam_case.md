# OpenFOAM Case Structure

The directory [`../openfoam_case`](../openfoam_case) contains the technical OpenFOAM 12 case used for the benchmark.

## Initial fields: `0/`

### `0/U`

The inlet is prescribed as a uniform axial velocity:

```text
inlet  : fixedValue (0.01 0 0)
outlet : zeroGradient
walls  : noSlip
```

### `0/p`

The pressure field is kinematic pressure:

```text
inlet  : zeroGradient
outlet : fixedValue 0
walls  : zeroGradient
```

## Physical model: `constant/`

`physicalProperties` defines constant kinematic viscosity

```text
nu = 1.111111111111e-4 m²/s
```

`momentumTransport` sets

```text
simulationType laminar
```

`constant/polyMesh/` is not stored: `blockMesh` generates it from `system/blockMeshDict`.

## Numerical controls: `system/`

- `blockMeshDict` defines the structured O-grid; `n` and `nx` set the refinement level.
- `controlDict` selects `foamRun` with `incompressibleFluid`.
- `fvSchemes` contains the steady spatial discretization.
- `fvSolution` defines linear solvers, SIMPLE controls, residual criteria, and relaxation.

## Solution directory

`530/` holds the converged `U` and `p` fields of the finest mesh (gzip-compressed; OpenFOAM and ParaView read them directly once `blockMesh` has been run).

## Rerunning the case

The full mesh study runs in `runs/`, without touching this directory:

```bash
sh scripts/run_mesh_study.sh
python3 scripts/postprocess.py
```

For a single run, work from a copy of the case, remove `530/` and execute:

```bash
blockMesh
checkMesh -allTopology -allGeometry
foamRun
```
