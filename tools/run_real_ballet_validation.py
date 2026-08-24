from __future__ import annotations

import hashlib
import json
from pathlib import Path

INDEX = Path('visualizer/public/real-plans/index.json')
OUT = Path('artifacts/real_ballet_validation.json')


def signature(plan: dict) -> str:
    payload = json.dumps({'motifs': plan['motifs'], 'sections': plan['sections']}, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(payload).hexdigest()


def main() -> int:
    entries = json.loads(INDEX.read_text()) if INDEX.exists() else []
    tracks = []
    sigs = set()
    overall = True
    for item in entries:
        plan = json.loads((Path('visualizer') / item['path'].lstrip('/')).read_text())
        transitions = plan['events']['transitions']
        motif_values = list(plan['motifs'].values())
        body_counts = [len(m['bodies']) for m in motif_values]
        architectures = sorted({m['architecture'] for m in motif_values})
        sig = signature(plan)
        sigs.add(sig)
        duration = float(plan['metadata']['duration'])
        spacing = [b['time'] - a['time'] for a, b in zip(transitions, transitions[1:])]
        checks = {
            'duration_matches_index': abs(duration - float(item['duration'])) < 0.01,
            'has_structural_plan': len(plan['motifs']) >= 1 and len(plan['sections']) >= 1,
            'has_selected_major_transition': len(transitions) >= 1,
            'transition_density_bounded': len(transitions) <= max(2, int(duration / 25.0) + 1),
            'transition_spacing_bounded': not spacing or min(spacing) >= 4.0,
            'morphology_varies': len(motif_values) == 1 or (max(body_counts) > min(body_counts) or len(architectures) > 1),
            'audio_link_exists': (Path('visualizer') / item['audio'].lstrip('/')).exists(),
        }
        status = all(checks.values())
        overall &= status
        tracks.append({
            'id': item['id'],
            'label': item['label'],
            'duration': duration,
            'motif_count': len(plan['motifs']),
            'section_count': len(plan['sections']),
            'bar_count': len(plan['bars']),
            'transition_count': len(transitions),
            'architectures': architectures,
            'body_count_range': [min(body_counts), max(body_counts)],
            'transition_times': [e['time'] for e in transitions],
            'transition_kinds': [e['kind'] for e in transitions],
            'scene_signature': sig,
            'checks': checks,
            'status': 'PASS' if status else 'FAIL',
        })
    suite_checks = {
        'at_least_five_real_tracks': len(tracks) >= 5,
        'distinct_scene_signatures': len(sigs) == len(tracks),
    }
    overall &= all(suite_checks.values())
    result = {
        'ballet_plan_version': tracks and json.loads((Path('visualizer') / entries[0]['path'].lstrip('/')).read_text())['metadata']['ballet_plan_version'],
        'suite_checks': suite_checks,
        'tracks': tracks,
        'overall': 'PASS' if overall else 'FAIL',
    }
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    for track in tracks:
        print(f"{track['status']:4} {track['label']} — motifs={track['motif_count']} sections={track['section_count']} transitions={track['transition_count']} architectures={','.join(track['architectures'])}")
    print('OVERALL', result['overall'])
    return 0 if overall else 1


if __name__ == '__main__':
    raise SystemExit(main())
