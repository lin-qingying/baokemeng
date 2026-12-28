#!/usr/bin/env bash
# Rebuild in a COPY of the extracted package, with Blender 4.3.2, scipy, PIL and NumPy.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p models exports technical reports  renders
B="${BLENDER:-blender}"; THREADS="${BLENDER_THREADS:-2}"
run(){ "$B" -b "$1" -t "$THREADS" --python-exit-code 30 --python "$2" "${@:3}"; }
ONLYBUILD=1 OUT="$PWD/technical" SEED="$PWD/scripts/create.py" "$B" -b -t "$THREADS" --python-exit-code 30 --python scripts/semantic_cage.py
run technical/004小火龙-全新造型.blend scripts/cage_fingerprint.py -- "$PWD/technical/绑定前指纹.json"
cmp technical/冻结指纹.json technical/绑定前指纹.json
run technical/004小火龙-全新造型.blend scripts/rig_setup.py
run technical/绑定候选.blend scripts/bind_approved_actions.py
cp models/model.blend model.blend
run model.blend scripts/export_runtime.py
if [[ "${1:-}" = "--build-only" ]]; then exit 0; fi
run model.blend scripts/functional.py
run model.blend scripts/full_audit.py -- source
"$B" -b -t "$THREADS" --python-exit-code 30 --python scripts/full_audit.py -- cold
