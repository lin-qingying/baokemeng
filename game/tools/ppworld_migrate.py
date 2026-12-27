# -*- coding: utf-8 -*-
"""PPWorld 数据版本检测与迁移 / 重建工具

功能：
  - 检测数据根目录（data/ppworld 或 variants/chunk_32|128）的格式版本与图层完整性
  - 旧版本（format_version < 当前版本）→ 备份 manifest/index 后调用构建器迁移重建
  - 同版本但缺失图层/文件 → 增量重建缺失文件
  - 旧格式（如 KMAP）或未初始化 → 直接重建
  - 输出 build/migration_report.json

用法：
  python tools/ppworld_migrate.py                 # 检测并迁移（64m 默认数据）
  python tools/ppworld_migrate.py --chunk-size=32
  python tools/ppworld_migrate.py --dry-run       # 只检测不执行
  python tools/ppworld_migrate.py --no-verify     # 跳过迁移后校验
  python tools/ppworld_migrate.py --self-test     # 检测逻辑自检（临时目录，不改真实数据）
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppworld_build as B  # noqa: E402

ROOT = B.ROOT
REQUIRED_VERSION = B.VERSION

REQUIRED_REL = [
    "manifest.json",
    "coordinate_system.json",
    "build/index.json",
    "build/terrain/fallback_coarse.hgt",
    "terrain/special_geometry/special_geometry.json",
    "geography/lakes/lakes.json",
    "geography/rivers/rivers.json",
    "infrastructure/roads/roads.json",
    "settlements/buildings.json",
    "objects/landmarks/landmarks.json",
    "objects/vegetation/vegetation.json",
    "terrain/height/c_0_0.hgt",
    "terrain/material_weights/c_0_0.wgt",
    "terrain/surface_type/c_0_0.srf",
    "geography/surface_masks/c_0_0.msk",
    "objects/vegetation/c_0_0.veg",
    "build/navigation/c_0_0.nav",
]


def out_dir(chunk_size):
    if chunk_size == 64:
        return os.path.join(ROOT, "data", "ppworld")
    return os.path.join(ROOT, "data", "ppworld_variants", "chunk_%d" % chunk_size)


def _resolve_path(val):
    if os.path.isabs(val):
        return os.path.abspath(val)
    cands = [os.path.abspath(val), os.path.join(ROOT, val), os.path.join(os.path.dirname(ROOT), val)]
    for c in cands:
        if os.path.exists(c):
            return os.path.abspath(c)
    return os.path.abspath(val)


def resolve_target(argv):
    """解析 --region / --data / --chunk-size，返回 (data_dir, builder_args, verify_args, chunk_size, region_id)。"""
    args = B._parse_cli(argv)
    region_id = args.get("region") if isinstance(args.get("region"), str) else None
    data_arg = args.get("data") if isinstance(args.get("data"), str) else None
    chunk_arg = int(args["chunk-size"]) if isinstance(args.get("chunk-size"), str) else None
    if region_id:
        data_dir = B.region_dir(region_id)
        cs = chunk_arg
        if cs is None:
            try:
                with open(os.path.join(data_dir, "build", "index.json"), "r", encoding="utf-8") as f:
                    cs = int(json.load(f)["world"]["chunk_size"])
            except Exception:
                cs = 64
        extra = ["--chunk-size=%d" % cs] if cs != 64 else []
        return data_dir, ["--region=%s" % region_id] + extra, ["--region=%s" % region_id] + extra, cs, region_id
    if data_arg:
        data_dir = _resolve_path(data_arg)
        design_dir = os.path.join(data_dir, "design")
        if os.path.exists(os.path.join(design_dir, "region.json")):
            cs = chunk_arg or 64
            extra = ["--chunk-size=%d" % cs] if cs != 64 else []
            return (data_dir,
                    ["--design=%s" % design_dir, "--out=%s" % data_dir] + extra,
                    ["--data=%s" % data_dir] + extra,
                    cs, None)
        cs = chunk_arg or 64
        extra = ["--chunk-size=%d" % cs] if cs != 64 else []
        return data_dir, extra, extra, cs, None
    cs = chunk_arg or 64
    extra = ["--chunk-size=%d" % cs] if cs != 64 else []
    return out_dir(cs), extra, extra, cs, None


def detect(data_dir):
    """纯检测：返回版本/完整性/建议动作。"""
    manifest_path = os.path.join(data_dir, "manifest.json")
    result = {
        "data_dir": data_dir,
        "required_version": REQUIRED_VERSION,
        "exists": os.path.exists(manifest_path),
        "format": "",
        "version": 0,
        "status": "",
        "action": "",
        "missing": [],
    }
    missing = []
    for rel in REQUIRED_REL:
        if not os.path.exists(os.path.join(data_dir, rel.replace("/", os.sep))):
            missing.append(rel)
    result["missing"] = missing
    if not result["exists"]:
        result["status"] = "not_initialized"
        result["action"] = "rebuild"
        return result
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            md = json.load(f)
    except Exception:
        md = {}
    fmt = str(md.get("format", ""))
    ver = int(md.get("format_version", 0) or 0)
    result["format"] = fmt
    result["version"] = ver
    if fmt != "PPWorld":
        result["status"] = "legacy_incompatible"
        result["action"] = "rebuild"
    elif ver < REQUIRED_VERSION:
        result["status"] = "needs_migration"
        result["action"] = "migrate_rebuild"
    elif missing:
        result["status"] = "incomplete"
        result["action"] = "rebuild_missing"
    else:
        result["status"] = "up_to_date"
        result["action"] = "none"
    return result


def run_builder(extra_args=None):
    cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ppworld_build.py")]
    cmd.extend(extra_args or [])
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"cmd": cmd, "returncode": proc.returncode,
            "stdout_tail": (proc.stdout or "").strip().splitlines()[-8:],
            "stderr_tail": (proc.stderr or "").strip().splitlines()[-8:]}


def run_verify(extra_args=None):
    cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ppworld_verify.py")]
    cmd.extend(extra_args or [])
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"cmd": cmd, "returncode": proc.returncode,
            "stdout_tail": (proc.stdout or "").strip().splitlines()[-4:]}


def migrate(chunk_size=64, dry_run=False, do_verify=True, data_dir=None, builder_args=None,
            verify_args=None, region_id=None):
    data_dir = data_dir or out_dir(chunk_size)
    before = detect(data_dir)
    report = {
        "format_version": REQUIRED_VERSION,
        "generator": "tools/ppworld_migrate.py",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "chunk_size": chunk_size,
        "region_id": region_id or "",
        "data_dir": data_dir,
        "dry_run": bool(dry_run),
        "before": before,
        "backup_dir": "",
        "builder": None,
        "verify": None,
        "after": None,
        "actions": [],
        "ok": True,
    }
    if before["status"] == "up_to_date":
        report["actions"].append("up_to_date: 无需迁移")
        report["after"] = before
        if not dry_run:
            _write_report(data_dir, report)
        return report
    if dry_run:
        report["actions"].append("dry_run: 将执行 %s（缺失 %d 个文件）" % (before["action"], len(before["missing"])))
        report["after"] = before
        return report

    # 旧版本迁移：备份 manifest / index
    if before["exists"] and before["version"] < REQUIRED_VERSION:
        backup_dir = os.path.join(data_dir, "build", "migration_backup_v%d" % before["version"])
        os.makedirs(backup_dir, exist_ok=True)
        for rel in ("manifest.json", "build/index.json", "coordinate_system.json"):
            src = os.path.join(data_dir, rel.replace("/", os.sep))
            if os.path.exists(src):
                dst = os.path.join(backup_dir, rel.replace("/", os.sep))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
        report["backup_dir"] = backup_dir
        report["actions"].append("backup: v%d manifest/index -> %s" % (before["version"], backup_dir))

    if before["status"] == "needs_migration":
        report["actions"].append("migrate: 调用构建器从 v%d 迁移重建到 v%d" % (before["version"], REQUIRED_VERSION))
    elif before["status"] == "incomplete":
        report["actions"].append("repair: 增量重建缺失文件 %s" % ", ".join(before["missing"][:8]))
    else:
        report["actions"].append("rebuild: %s（%s）" % (before["status"], before["format"] or "无格式"))

    report["builder"] = run_builder(builder_args)
    if report["builder"]["returncode"] != 0:
        report["ok"] = False
        report["actions"].append("error: 构建器失败 rc=%d" % report["builder"]["returncode"])
        report["after"] = detect(data_dir)
        _write_report(data_dir, report)
        return report
    report["actions"].append("build: 完成")

    if do_verify:
        report["verify"] = run_verify(verify_args)
        if report["verify"]["returncode"] != 0:
            report["ok"] = False
            report["actions"].append("error: 校验失败 rc=%d" % report["verify"]["returncode"])
        else:
            report["actions"].append("verify: 全部通过")

    after = detect(data_dir)
    report["after"] = after
    if after["status"] != "up_to_date":
        report["ok"] = False
        report["actions"].append("error: 迁移后状态仍为 %s" % after["status"])
    _write_report(data_dir, report)
    return report


def _write_report(data_dir, report):
    build_dir = os.path.join(data_dir, "build")
    if not os.path.isdir(build_dir):
        return
    with open(os.path.join(build_dir, "migration_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
        f.write("\n")


def self_test():
    tmp = tempfile.mkdtemp(prefix="ppworld_migrate_")
    checks = []

    def make_dir(name, manifest=None, files=None):
        d = os.path.join(tmp, name)
        os.makedirs(d, exist_ok=True)
        if manifest is not None:
            with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(manifest, f)
        for rel in (files if files is not None else REQUIRED_REL):
            if rel == "manifest.json":
                continue
            p = os.path.join(d, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(b"{}")
        return d

    try:
        # 1) 未初始化
        d = make_dir("empty", manifest=None, files=[])
        r = detect(d)
        checks.append(("not_initialized", r["status"] == "not_initialized" and r["action"] == "rebuild", r["status"]))
        # 2) 旧版本 v1 → 迁移重建
        d = make_dir("v1", {"format": "PPWorld", "format_version": 1})
        r = detect(d)
        checks.append(("v1_needs_migration", r["status"] == "needs_migration" and r["action"] == "migrate_rebuild",
                       "%s/%s" % (r["status"], r["action"])))
        # 3) 旧格式 KMAP → 重建
        d = make_dir("kmap", {"format": "KMAP", "format_version": 2})
        r = detect(d)
        checks.append(("legacy_kmap", r["status"] == "legacy_incompatible" and r["action"] == "rebuild",
                       "%s/%s" % (r["status"], r["action"])))
        # 4) 当前版本但缺文件 → 增量修复
        d = make_dir("incomplete", {"format": "PPWorld", "format_version": REQUIRED_VERSION},
                     [x for x in REQUIRED_REL if x != "terrain/surface_type/c_0_0.srf"])
        r = detect(d)
        checks.append(("incomplete_layer", r["status"] == "incomplete" and r["action"] == "rebuild_missing"
                       and "terrain/surface_type/c_0_0.srf" in r["missing"],
                       "%s missing=%d" % (r["status"], len(r["missing"]))))
        # 5) 完整当前版本 → 无需迁移
        d = make_dir("ok", {"format": "PPWorld", "format_version": REQUIRED_VERSION})
        r = detect(d)
        checks.append(("up_to_date", r["status"] == "up_to_date" and r["action"] == "none", r["status"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok_all = all(c[1] for c in checks)
    for name, ok, detail in checks:
        print("[%s] %s: %s" % ("PASS" if ok else "FAIL", name, detail))
    print("migration self-test: %s (%d checks)" % ("PASS" if ok_all else "FAIL", len(checks)))
    return 0 if ok_all else 1


def main():
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    data_dir, builder_args, verify_args, chunk_size, region_id = resolve_target(sys.argv[1:])
    if chunk_size not in (32, 64, 128):
        raise SystemExit("--chunk-size must be 32, 64 or 128")
    report = migrate(chunk_size, dry_run="--dry-run" in sys.argv, do_verify="--no-verify" not in sys.argv,
                     data_dir=data_dir, builder_args=builder_args, verify_args=verify_args,
                     region_id=region_id)
    print("[migrate] target=%s%s chunk=%dm before=%s(v%d) action=%s" % (
        report["data_dir"], (" region=" + region_id) if region_id else "",
        chunk_size, report["before"]["status"], report["before"]["version"], report["before"]["action"]))
    for a in report["actions"]:
        print("[migrate]  ", a)
    if report.get("builder") and report["builder"]["returncode"] != 0:
        print("\n".join(report["builder"]["stderr_tail"]))
    print("[migrate] after=%s ok=%s" % (report["after"]["status"] if report["after"] else "?", report["ok"]))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
