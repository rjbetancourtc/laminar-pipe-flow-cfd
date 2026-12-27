#!/bin/sh
# Mesh-independence study: runs the case on three structured meshes.
# Requires a sourced OpenFOAM 12 environment. Output goes to runs/ (not tracked).
# Usage: sh scripts/run_mesh_study.sh [n ...]      (default: 8 12 18)
cd "${0%/*}/.." || exit 1
[ $# -gt 0 ] || set -- 8 12 18
for n in "$@"
do
    run=runs/n$n
    if [ -e "$run" ]; then echo "$run already exists: skipped"; continue; fi
    mkdir -p "$run/constant"
    cp -r openfoam_case/0 openfoam_case/system "$run/"
    cp openfoam_case/constant/physicalProperties openfoam_case/constant/momentumTransport "$run/constant/"
    sed -i "s/^n  *[0-9][0-9]*;/n   $n;/; s/^nx  *[0-9][0-9]*;/nx  $((5*n));/" "$run/system/blockMeshDict"
    echo "== n = $n"
    ( cd "$run" &&
      blockMesh > log.blockMesh 2>&1 &&
      checkMesh -allTopology -allGeometry > log.checkMesh 2>&1 &&
      foamRun > log.foamRun 2>&1 &&
      grep 'solution converged' log.foamRun ) || { echo "FAILED: see $run/log.*"; exit 1; }
done
