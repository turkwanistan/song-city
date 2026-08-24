from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path("visualizer/public/plans")
OUT = Path("artifacts/ballet_acceptance.json")


def load(name: str):
    return json.loads((ROOT / f"{name}.json").read_text())


def motif_signature(motif: dict) -> str:
    payload = json.dumps(motif, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def check(name: str, condition: bool, evidence: dict):
    return {"name": name, "status": "PASS" if condition else "FAIL", "evidence": evidence}


def main() -> int:
    abab = load("abab")
    buildup = load("gradual_buildup")
    hard = load("hard_transition")
    stereo = load("stereo_motion")
    silence = load("silence")
    low = load("sine_60hz")
    high = load("sine_8khz")
    click = load("click_120")

    checks = []
    labels = [s["motif_id"] for s in abab["sections"]]
    checks.append(check("abab recurrence", labels == ["A", "B", "A", "B"] and abab["sections"][2]["mutation"] < 0.001, {"labels": labels, "A_signature": motif_signature(abab["motifs"]["A"]), "A_repeat_mutation": abab["sections"][2]["mutation"]}))

    bp = buildup["bars"]
    checks.append(check("buildup tension", bp[-1]["pressure"] > bp[0]["pressure"] + 0.4 and bp[-1]["orbit_scale"] < bp[0]["orbit_scale"] - 0.2 and bp[-1]["angular_velocity"] > bp[0]["angular_velocity"] + 0.4, {"first": bp[0], "last": bp[-1]}))

    tr = hard["events"]["transitions"][0]
    a_count = len(hard["motifs"]["A"]["bodies"])
    b_count = len(hard["motifs"]["B"]["bodies"])
    checks.append(check("hard structural transition", tr["novelty"] > 0.75 and abs(a_count - b_count) >= 2 and hard["motifs"]["A"]["architecture"] != hard["motifs"]["B"]["architecture"], {"transition": tr, "A_bodies": a_count, "B_bodies": b_count, "A_architecture": hard["motifs"]["A"]["architecture"], "B_architecture": hard["motifs"]["B"]["architecture"]}))

    pans = [s["pan"] for s in stereo["curves"]["samples"]]
    widths = [s["width"] for s in stereo["curves"]["samples"]]
    checks.append(check("stereo dense-only", not stereo["sections"] and max(pans) - min(pans) > 1.6 and max(widths) > 0.45, {"pan_min": min(pans), "pan_max": max(pans), "width_max": max(widths), "beats": len(stereo["events"]["beats"]), "bars": len(stereo["bars"])}))

    checks.append(check("silence restraint", silence["global"]["silence"] and silence["global"]["density_budget"] <= 0.12 and len(silence["motifs"]["FREE"]["bodies"]) == 1, {"density_budget": silence["global"]["density_budget"], "bodies": len(silence["motifs"]["FREE"]["bodies"])}))

    lm, hm = low["motifs"]["FREE"], high["motifs"]["FREE"]
    low_radius, high_radius = lm["bodies"][0]["radius"], hm["bodies"][0]["radius"]
    checks.append(check("bass-vs-air grayscale geometry", lm["architecture"] == "monolith" and hm["architecture"] == "filigree" and low_radius > high_radius * 2 and len(hm["bodies"]) >= len(lm["bodies"]) + 5, {"low": {"architecture": lm["architecture"], "primary_radius": low_radius, "body_count": len(lm["bodies"]), "ring_count": lm["ring_count"]}, "high": {"architecture": hm["architecture"], "primary_radius": high_radius, "body_count": len(hm["bodies"]), "ring_count": hm["ring_count"]}}))

    checks.append(check("rhythm coherent impulses", len(click["events"]["beats"]) == 20 and len(click["motifs"]) == 1 and len(click["motifs"]["A"]["bodies"]) <= 4, {"beat_events": len(click["events"]["beats"]), "motif_count": len(click["motifs"]), "body_count": len(click["motifs"]["A"]["bodies"])}))

    result = {"ballet_plan_version": abab["metadata"]["ballet_plan_version"], "checks": checks, "overall": "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL"}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for c in checks:
        print(f"{c['status']:4} {c['name']}")
    print("OVERALL", result["overall"])
    return 0 if result["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
