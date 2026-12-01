"""Build the cross-machine NILM portable package (staging + zip + sha256).

Included: source code, docs, processed UK-DALE/PLAID data, attention ONNX models,
WHITED RF classifier, seeded SQLite DB, the course repo snapshot + bundle, and
setup/check scripts. Excluded: raw datasets, .venv/node_modules/.git of NILM,
baseline/dilated weights (large), generated videos/derived npz.

Run from the workspace root:
    python NILM/report_build/build_portable_package.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NILM = ROOT / "NILM"
COURSE = ROOT / "NILM_course"
SRC_SETUP = NILM / "packaging"
STAGE_ROOT = ROOT / "_portable"
STAGE = STAGE_ROOT / "NILM_Portable_2026-11-25"
ZIP_PATH = ROOT / "NILM_Portable_2026-11-25.zip"
BUNDLE = ROOT / "NILM_course_integration_2026-11-25.bundle"
APPLIANCES = ["fridge", "kettle", "microwave", "dishwasher", "washing_machine"]


def git_rev(repo: Path, ref: str = "HEAD") -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", ref],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def ignore_nilm(directory: str, names: list[str]) -> set[str]:
    """Skip heavy/generated paths while copying NILM."""
    d = Path(directory)
    ignored: set[str] = set()
    generic = {
        ".git", ".venv", "venv", "node_modules", "dist", "__pycache__",
        ".tools", ".tmp", ".idea", ".cursor", "his_whited", "demo_review",
    }
    for n in names:
        if n in generic or n.endswith(".log") or n.endswith(".pyc"):
            ignored.add(n)
        if d == NILM / "data" and n == "raw":
            ignored.add(n)  # raw datasets: only selected manifests are copied below
        if d == NILM / "ml" and n == "checkpoints":
            ignored.add(n)  # checkpoints: only selected artifacts are copied below
        if d == NILM / "report_build" / "progress_report" and n.lower().endswith((".docx", ".pptx", ".pdf")):
            ignored.add(n)
    return ignored


def copytree(src: Path, dst: Path, ignore=None) -> None:
    shutil.copytree(src, dst, ignore=ignore)


def copy_file(src: Path, dst: Path) -> None:
    if not src.exists():
        print(f"[warn] missing {src}")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def copy_selected_checkpoints(dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    ckpt = NILM / "ml" / "checkpoints"
    kept = 0
    for p in sorted(ckpt.iterdir()):
        if not p.is_file():
            continue
        name = p.name
        include = (
            name.endswith("_attention.onnx")
            or name.endswith(".json")
            or name in {
                "whited_classifier.joblib",
                "whited_features.npz",
                "whited_index.json",
                "whited_metrics.json",
                "README.md",
                ".gitkeep",
            }
        )
        if include:
            shutil.copy2(p, dst / name)
            kept += 1
    print(f"checkpoints: kept {kept} files")


def copy_raw_manifests(dst: Path) -> None:
    raw = NILM / "data" / "raw"
    dst.mkdir(parents=True, exist_ok=True)
    for name in ("datasets_manifest.json", "manifest_ukdale.json", "manifest_whited.json"):
        copy_file(raw / name, dst / name)
    plaid = dst / "plaid"
    plaid.mkdir(exist_ok=True)
    for name in ("meta_2014.json", "meta_2017.json"):
        copy_file(raw / "plaid" / name, plaid / name)


def write_version(stage: Path) -> None:
    nilm_commit = git_rev(NILM)
    course_commit = git_rev(COURSE)
    text = f"""NILM portable package
package name      : NILM_Portable_2026-11-25
built at          : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
NILM tag          : post-midterm-freeze-2026-11-25
NILM commit       : {nilm_commit}
course repo tag   : integration-2026-11-25
course repo commit: {course_commit}
course main       : fast-forwarded to integration/2026-11-25

included:
  NILM/ source (backend, ml, web, mobile, adapters, scripts, openapi, HANDOFF, report_build)
  NILM/data/processed/ (UK-DALE windows + replay + PLAID 2017 grouped npz)
  NILM/ml/checkpoints/ (5 attention ONNX + JSON metrics + WHITED RF classifier)
  NILM/backend/nilm.db (seeded SQLite demo)
  NILM_course/ (.git + integrated tree) and the integration bundle
  docs/ (proposal, progress report, review response, guideline, next-steps plan)
  setup/ (portable_setup.ps1, portable_check.py)
  README_PORTABLE.md, MANIFEST.sha256

excluded: data/raw datasets, NILM/.git, .venv, node_modules, .tools,
          *.pt weights, baseline/dilated ONNX, report_build videos/derived npz
"""
    stage.joinpath("VERSION.txt").write_text(text, encoding="utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(stage: Path) -> None:
    lines = []
    for p in sorted(stage.rglob("*")):
        if not p.is_file() or p.name == "MANIFEST.sha256":
            continue
        rel = p.relative_to(stage).as_posix()
        lines.append(f"{sha256_file(p)}  {rel}")
    stage.joinpath("MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"manifest: {len(lines)} files")


def make_zip(stage: Path) -> None:
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    try:
        subprocess.run(
            ["tar", "-a", "-c", "-f", str(ZIP_PATH), "-C", str(stage), "."],
            check=True,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] tar failed ({exc}); falling back to shutil.make_archive")
        shutil.make_archive(str(ZIP_PATH.with_suffix("")), "zip", root_dir=stage)
    digest = sha256_file(ZIP_PATH)
    ZIP_PATH.with_suffix(".zip.sha256").write_text(
        f"{digest}  {ZIP_PATH.name}\n", encoding="utf-8"
    )
    print(f"zip: {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1e9:.2f} GB)")
    print(f"zip sha256: {digest}")


def rmtree_force(path: Path) -> None:
    """Remove a tree even when git's read-only objects are present."""

    def _onerror(func, p, exc_info):  # noqa: ANN001
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass

    try:
        shutil.rmtree(path, onexc=lambda f, p, e: _onerror(f, p, e))
    except TypeError:
        shutil.rmtree(path, onerror=_onerror)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-zip", action="store_true")
    args = parser.parse_args()

    if STAGE.exists():
        assert "_portable" in str(STAGE)
        rmtree_force(STAGE)
    STAGE.mkdir(parents=True)

    t0 = time.time()
    print("copying NILM source tree ...")
    copytree(NILM, STAGE / "NILM", ignore=ignore_nilm)
    print("copying selected checkpoints ...")
    copy_selected_checkpoints(STAGE / "NILM" / "ml" / "checkpoints")
    print("copying raw manifests ...")
    copy_raw_manifests(STAGE / "NILM" / "data" / "raw")

    print("copying docs ...")
    docs = STAGE / "docs"
    docs.mkdir()
    doc_sources = [
        (ROOT / "FYP042Proposal.docx", "FYP042Proposal.docx"),
        (ROOT / "FYP-042Progress Report (USP-8epoch).docx", "FYP-042Progress Report (USP-8epoch).docx"),
        (ROOT / "FYP-042Progress Report (USP-8epoch).pdf", "FYP-042Progress Report (USP-8epoch).pdf"),
        (ROOT / "NILM_Review_Response_11.25_v7_final.pptx", "NILM_Review_Response_11.25_v7_final.pptx"),
        (ROOT / "NILM_Review_Response_11.25_v7_final.pdf", "NILM_Review_Response_11.25_v7_final.pdf"),
        (ROOT / "FYP Guideline_20220829.pdf", "FYP Guideline_20220829.pdf"),
        (NILM / "docs" / "NEXT_STEPS_PLAN.md", "NEXT_STEPS_PLAN.md"),
        (NILM / "docs" / "NEXT_STEPS_PLAN.docx", "NEXT_STEPS_PLAN.docx"),
        (NILM / "docs" / "MIDTERM_PLAN_2026-11-19.xlsx", "MIDTERM_PLAN_2026-11-19.xlsx"),
    ]
    for src, name in doc_sources:
        copy_file(src, docs / name)

    print("copying course repo + bundle ...")
    copytree(COURSE, STAGE / "NILM_course")
    copy_file(BUNDLE, STAGE / BUNDLE.name)

    print("copying portable README/setup ...")
    copy_file(SRC_SETUP / "README_PORTABLE.md", STAGE / "README_PORTABLE.md")
    copy_file(SRC_SETUP / "setup" / "portable_setup.ps1", STAGE / "setup" / "portable_setup.ps1")
    copy_file(SRC_SETUP / "setup" / "portable_check.py", STAGE / "setup" / "portable_check.py")

    write_version(STAGE)
    write_manifest(STAGE)

    size = sum(p.stat().st_size for p in STAGE.rglob("*") if p.is_file())
    print(f"stage: {STAGE} ({size / 1e9:.2f} GB, {time.time() - t0:.1f}s)")
    if not args.skip_zip:
        make_zip(STAGE)


if __name__ == "__main__":
    main()
