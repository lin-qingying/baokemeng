#!/usr/bin/env bash
# Run in a separate work copy: rebuilding replaces the project & render deliverables in that copy.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models exports reports/全动态 technical textures work/点缓存 renders/动作裸渲 renders/冷GLB裸渲
export OPENBLAS_NUM_THREADS=1
B=(blender -b -t 2 --python-exit-code 7)
case "${1:-check}" in
 model)
  MODEL_OUT="$PWD/models/静态冻结.blend" "${B[@]}" -P scripts/build.py
  "${B[@]}" models/静态冻结.blend -P scripts/retopo_tail.py
  "${B[@]}" models/重拓扑候选.blend -P scripts/rig_008.py
  "${B[@]}" models/已绑定.blend -P scripts/scapula_008.py
  "${B[@]}" models/已绑定.blend -P scripts/animate_008.py
  "${B[@]}" model.blend -P scripts/finalize_source.py
  "${B[@]}" model.blend -P scripts/presentation_source.py
  "${B[@]}" model.blend -P scripts/export_008.py ;;
 check)
  "${B[@]}" model.blend -P scripts/measure.py
  "${B[@]}" model.blend -P scripts/neutral.py
  "${B[@]}" model.blend -P scripts/static_contact_detail.py
  "${B[@]}" model.blend -P scripts/functional_008.py
  python3 scripts/raw_gltf_008.py; python3 scripts/appearance_008.py; python3 scripts/bone_hierarchy.py
  "${B[@]}" -P scripts/cold_inventory.py
  "${B[@]}" model.blend -P scripts/audit_008.py -- source
  "${B[@]}" -P scripts/audit_008.py -- cold
  python3 scripts/topology_008.py; python3 scripts/contact_provenance.py; python3 scripts/motion_kinematics.py; python3 scripts/stance_report.py; python3 scripts/gate_summary.py; python3 scripts/交付实测.py ;;
 neutral)
  PCT=80 SAM=19 "${B[@]}" model.blend -P scripts/render.py
  SAM=24 "${B[@]}" model.blend -P scripts/render_home.py
  python3 scripts/sheet.py; python3 scripts/home_plate.py; python3 scripts/compare.py
  PCT=80 SAM=19 "${B[@]}" model.blend -P scripts/tail_views.py; python3 scripts/tail_sheet.py
  "${B[@]}" model.blend -P scripts/clean_portraits_008.py ;;
 render)
  "${B[@]}" model.blend -P scripts/pose_review.py
  COLD=1 MATCHED=1 VIEW_OUT="$PWD/renders/冷GLB裸渲" "${B[@]}" -P scripts/pose_review.py
  python3 scripts/motion_sheets.py; python3 scripts/proof_pair.py ;;
 *) echo '参数：model（从零重建）/check（独立全帧验证）/neutral（实模中立官方对照）/render（实际动画裸渲）' >&2;exit 2;;
esac
