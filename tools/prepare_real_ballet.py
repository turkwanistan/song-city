from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ballet.compiler import compile_scene_plan_files

ANALYSIS_ROOT = Path('output/real')
PLAN_ROOT = Path('visualizer/public/real-plans')
AUDIO_ROOT = Path('visualizer/public/real-audio')
PRIVATE_AUDIO = Path('private_audio')


def slug(text: str) -> str:
    value = re.sub(r'[^a-z0-9]+', '_', text.lower()).strip('_')
    return value[:96] or 'track'


def main() -> int:
    PLAN_ROOT.mkdir(parents=True, exist_ok=True)
    AUDIO_ROOT.mkdir(parents=True, exist_ok=True)
    entries = []
    for root in sorted(p for p in ANALYSIS_ROOT.iterdir() if (p / 'telemetry.json').exists()):
        telemetry = json.loads((root / 'telemetry.json').read_text())
        filename = telemetry['source']['filename']
        source = PRIVATE_AUDIO / filename
        if not source.exists():
            print(f'SKIP missing source audio: {filename}')
            continue
        track_id = slug(Path(filename).stem)
        plan_path = PLAN_ROOT / f'{track_id}.json'
        plan = compile_scene_plan_files(root, plan_path)
        audio_path = AUDIO_ROOT / f'{track_id}{source.suffix.lower()}'
        if audio_path.exists() or audio_path.is_symlink():
            audio_path.unlink()
        rel_target = os.path.relpath(source.resolve(), start=audio_path.parent.resolve())
        audio_path.symlink_to(rel_target)
        entries.append({
            'id': f'real__{track_id}',
            'label': Path(filename).stem,
            'path': f'/public/real-plans/{plan_path.name}',
            'audio': f'/public/real-audio/{audio_path.name}',
            'duration': plan['metadata']['duration'],
            'motifs': list(plan['motifs']),
            'real': True,
        })
        print(f"{entries[-1]['id']}: {plan_path}")
    (PLAN_ROOT / 'index.json').write_text(json.dumps(entries, indent=2, sort_keys=True) + '\n')
    print(f'prepared {len(entries)} real tracks')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
