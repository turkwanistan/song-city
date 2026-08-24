from __future__ import annotations

import argparse
import json
from pathlib import Path

from ballet.compiler import compile_scene_plan_files


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Song City telemetry into deterministic Gravitational Ballet scene plans")
    parser.add_argument("input", nargs="?", help="directory containing telemetry.json + frames.npz")
    parser.add_argument("output", nargs="?", help="scene-plan.json destination")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--fixtures", action="store_true", help="compile all retained acceptance fixtures for the visualizer")
    args = parser.parse_args()

    if args.fixtures:
        root = Path("artifacts/acceptance/outputs")
        target = Path("visualizer/public/plans")
        target.mkdir(parents=True, exist_ok=True)
        index = []
        for fixture in sorted(p for p in root.iterdir() if (p / "telemetry.json").exists()):
            out = target / f"{fixture.name}.json"
            plan = compile_scene_plan_files(fixture, out, seed=args.seed)
            index.append({"id": fixture.name, "duration": plan["metadata"]["duration"], "motifs": list(plan["motifs"])})
            print(f"{fixture.name}: {out}")
        (target / "index.json").write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")
        return 0

    if not args.input or not args.output:
        parser.error("input and output are required unless --fixtures is used")
    compile_scene_plan_files(args.input, args.output, seed=args.seed)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
