"""Command-line interface for Song City Telemetry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import analyze_song


SPARK = " .:-=+*#%@"


def _spark(values: list[float], width: int = 48) -> str:
    if not values:
        return "(none)"
    if len(values) > width:
        reduced = []
        for i in range(width):
            start = i * len(values) // width
            end = max(start + 1, (i + 1) * len(values) // width)
            reduced.append(sum(values[start:end]) / (end - start))
        values = reduced
    lo = min(values)
    hi = max(values)
    if hi - lo <= 1e-12:
        return SPARK[0] * len(values)
    return "".join(SPARK[min(len(SPARK) - 1, max(0, round((x - lo) / (hi - lo) * (len(SPARK) - 1))))] for x in values)


def inspect_output(output_dir: str | Path) -> str:
    root = Path(output_dir)
    telemetry = json.loads((root / "telemetry.json").read_text())
    report = json.loads((root / "report.json").read_text())
    bars = telemetry.get("bars", [])
    lines = [
        f"Song City Telemetry schema {telemetry['schema_version']}",
        f"source={telemetry['source']['filename']} sha256={telemetry['source']['sha256'][:12]}...",
        f"duration={report['duration_seconds']:.3f}s bpm={report['bpm']} frames={telemetry['dense']['frame_count']} onsets={report['onset_count']}",
        f"loudness={report.get('integrated_lufs')} LUFS lra={report.get('loudness_range_lu')} LU",
        f"beats={report['beat_count']} bars={report['bar_count']} sections={report['section_count']} pattern={report['section_pattern'] or '(none)'}",
        f"energy     {_spark([float(b['average_energy']) for b in bars])}",
        f"bass       {_spark([float(b['bass']) for b in bars])}",
        f"brightness {_spark([float(b['brightness']) for b in bars])}",
        f"percussive {_spark([float(b['percussiveness']) for b in bars])}",
        f"stereo     {_spark([float(b['stereo_width']) for b in bars])}",
        f"transition time={report['largest_transition']['time']:.3f}s novelty={report['largest_transition']['novelty']:.3f}",
        f"payload={report['payload_size_bytes']}B runtime={report['runtime_seconds']:.3f}s rtf={report['real_time_factor']:.3f}",
    ]
    warnings = report.get("warnings") or []
    if warnings:
        lines.append("warnings=" + " | ".join(warnings))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m songcity_telemetry")
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze", help="analyze one audio file")
    analyze.add_argument("audio")
    analyze.add_argument("--output-root", default="output")
    inspect = sub.add_parser("inspect", help="inspect an analysis output directory")
    inspect.add_argument("output_dir")
    args = parser.parse_args(argv)
    if args.command == "analyze":
        out = analyze_song(args.audio, args.output_root)
        print(out)
        print(inspect_output(out))
        return 0
    if args.command == "inspect":
        print(inspect_output(args.output_dir))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
