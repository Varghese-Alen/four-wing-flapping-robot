#!/usr/bin/env bash
# usage: run_case.sh CASE_DIR [mesh|solve|all]
set -e; here="$(cd "$(dirname "$0")" && pwd)"; source "$here/of-env.sh"; cd "$1"; m=${2:-all}
np=$(grep -o 'numberOfSubdomains [0-9]*' system/decomposeParDict | cut -d' ' -f2)
if [ $m != solve ]; then blockMesh >log.blockMesh 2>&1; surfaceFeatures >log.features 2>&1; snappyHexMesh -overwrite >log.snappy 2>&1; checkMesh >log.checkMesh 2>&1 || true; grep -E 'cells:|Mesh OK|Failed|non-orthogonality|skewness' log.checkMesh; fi
if [ $m != mesh ]; then rm -rf processor* postProcessing; for t in [0-9]*; do if [ "$t" != 0 ]; then rm -rf "$t"; fi; done;  # always start from rest, never from a stale time folder
 decomposePar >log.decompose 2>&1; "$MPIEXEC" -n $np -genvlist PATH,WM_PROJECT_DIR,MPI_BUFFER_SIZE,FOAM_ETC,WM_PROJECT,WM_PROJECT_VERSION,WM_OPTIONS,FOAM_LIBBIN foamRun -parallel >log.foamRun 2>&1; tail -3 log.foamRun; fi
