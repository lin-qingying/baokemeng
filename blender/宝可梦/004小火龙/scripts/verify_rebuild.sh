#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Run from the already EXTRACTED candidate directory in another location. Never
# compare against the active worktree's mutable outputs. Copy here before running.
expected=$(sha256sum exports/model.glb | cut -d' ' -f1)
bash scripts/rebuild.sh --build-only
actual=$(sha256sum exports/model.glb | cut -d' ' -f1)
printf 'original=%s\nreconstructed=%s\n' "$expected" "$actual"; test "$actual" = "$expected"
