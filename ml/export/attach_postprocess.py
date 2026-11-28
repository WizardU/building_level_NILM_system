"""Attach the post-processing evidence to the serving manifest (no behaviour change).

Reads ``ml/checkpoints/postprocess_serving/postprocess_summary.json`` (produced
by ``eval.postprocess_report`` against the *serving* ONNX) and writes a
``postprocess`` block per appliance into ``model_manifest.json``:

* the validation-selected configuration and the validation/test deltas;
* ``apply: false`` everywhere, because the validation gains do not transfer to
  test for two of five appliances. The block is evidence, not configuration,
  until a larger validation split or a per-appliance dev split exists.

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe -m export.attach_postprocess
"""

from __future__ import annotations

import json
from pathlib import Path

from preprocess.config import ROOT

CKPT = ROOT / "ml" / "checkpoints"
SUMMARY = CKPT / "postprocess_serving" / "postprocess_summary.json"
MANIFEST = CKPT / "model_manifest.json"

#: a validation gain below this is not treated as transferable evidence
MIN_VAL_GAIN = 0.02


def main() -> None:
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    for appliance, entry in manifest.get("appliances", {}).items():
        evidence = summary.get("appliances", {}).get(appliance)
        if evidence is None:
            continue
        baseline_val = evidence["baseline"]["val"]["event_f1"]
        post_val = evidence["protocols"]["recall_floor"]["val"]["event_f1"]
        baseline_test = evidence["baseline"]["test"]["event_f1"]
        post_test = evidence["protocols"]["recall_floor"]["test"]["event_f1"]
        val_gain = post_val - baseline_val
        entry["postprocess"] = {
            "config": evidence["protocols"]["recall_floor"]["config"],
            "val_event_f1": {"baseline": round(baseline_val, 4), "post": round(post_val, 4), "gain": round(val_gain, 4)},
            "test_event_f1": {"baseline": round(baseline_test, 4), "post": round(post_test, 4), "gain": round(post_test - baseline_test, 4)},
            "apply": False,
            "reason": (
                "validation gain below the transfer threshold"
                if val_gain < MIN_VAL_GAIN
                else "validation gain present but the test gain has the opposite sign"
                if (post_test - baseline_test) < 0
                else "validation gain transfers to test, but the feature is not wired into serving yet"
            ),
            "source": str(SUMMARY.relative_to(ROOT)).replace("\\", "/"),
            "note": "serving does not apply this yet; the block documents the operating point only",
        }
        print(
            f"{appliance:16} val {baseline_val:.3f}->{post_val:.3f} ({val_gain:+.3f})  "
            f"test {baseline_test:.3f}->{post_test:.3f} ({post_test - baseline_test:+.3f})  apply=False"
        )

    manifest["postprocess_summary"] = {
        "macro_test_event_f1": {
            "baseline": summary["macro"]["baseline_test"]["event_f1"],
            "post": summary["macro"]["recall_floor_test"]["event_f1"],
        },
        "macro_test_mae": {
            "baseline": summary["macro"]["baseline_test"]["mae_post"],
            "post": summary["macro"]["recall_floor_test"]["mae_post"],
        },
        "applied": False,
        "finding": (
            "Post-processing lifts macro test Event F1 by ~0.02 when applied blindly, but the "
            "validation-selected operating point transfers for only 3 of 5 appliances; the microwave "
            "gain seen on the pre-routing models disappeared because routing already picks a better "
            "microwave model (0.475 without post-processing)."
        ),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nupdated {MANIFEST}")


if __name__ == "__main__":
    main()
