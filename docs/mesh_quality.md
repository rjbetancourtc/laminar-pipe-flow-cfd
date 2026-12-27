# Mesh Quality and Mesh Independence

## Final mesh composition

The final mesh is a structured O-grid of hexahedra generated with `blockMesh`: a square core block and four outer blocks, refined towards the wall (`openfoam_case/system/blockMeshDict`, `n = 18`).

| Quantity | Value |
|---|---:|
| Points | 150,787 |
| Faces | 442,260 |
| Internal faces | 432,540 |
| Cells (all hexahedra) | 145,800 |
| Boundary patches | 3 (`inlet`, `outlet`, `walls`) |

## Final quality metrics

| Metric | Value |
|---|---:|
| Max aspect ratio | 5.2865 |
| Max non-orthogonality | 36.996° |
| Mean non-orthogonality | 5.751° |
| Max skewness | 0.51393 |
| Minimum determinant | 0.33708 |
| Total mesh volume | 3.92200842e-03 m³ |
| Difference from exact volume | 0.127 % |

`checkMesh -allTopology -allGeometry` reports `Mesh OK` for the three levels.

## Mesh independence

| n | Cells | SIMPLE iterations | dp/dx [Pa/m] | Error vs 3.2 Pa/m | Velocity L2 error |
|---:|---:|---:|---:|---:|---:|
| 8 | 12,800 | 146 | 3.2235 | +0.73 % | 0.99 % |
| 12 | 43,200 | 260 | 3.2119 | +0.37 % | 0.44 % |
| 18 | 145,800 | 530 | 3.2063 | +0.20 % | 0.19 % |

Refinement ratio 1.5, gradient fitted over 0.25 m < x < 0.45 m. Observed order **1.78**, Richardson-extrapolated gradient **3.2011 Pa/m**, fine-grid GCI **0.21 %** (safety factor 1.25).

Data: [`../data/mesh_independence.csv`](../data/mesh_independence.csv), [`../data/grid_convergence.csv`](../data/grid_convergence.csv).

## Superseded tetrahedral meshes

The previous version of this case used a tetrahedral/prism mesh (33,917 cells) and overpredicted the developed gradient by 6.2 %. With identical physics, schemes and solver settings, the structured mesh reduces that error to 0.20 %, so the discrepancy came from the mesh. That version is preserved in the Git history (commit `28deb98`).

### Their evolution

The mesh was improved through multiple states. The important observation is that simply increasing element count did not automatically improve the determinant criterion.

| Mesh state | Cells | Tetrahedra | Prisms | Cells with determinant < 0.001 | Max skewness | Result |
|---|---:|---:|---:|---:|---:|---|
| Initial | 4,882 | 4,882 | 0 | 39 | 0.5873 | failed one check |
| Iteration 1 | 21,920 | 21,920 | 0 | 148 | 0.6674 | failed one check |
| Last tetrahedral/prism mesh | 33,917 | 22,825 | 11,092 | 0 | 0.5419 | Mesh OK |

The last of these meshes also improved geometric volume representation:

```text
exact cylindrical volume = 3.926990817e-3 m³
tet/prism volume          = 3.912657850e-3 m³
relative difference       ≈ 0.3650 %
```

The detailed mesh history is provided in [`../data/mesh_iteration_history.csv`](../data/mesh_iteration_history.csv).
