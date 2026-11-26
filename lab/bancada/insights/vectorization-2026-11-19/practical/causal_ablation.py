"""Ablate existing Inkvec stages; reuse the frozen common renderer and inputs."""
import json
import os
import pathlib
import subprocess
import sys

from PIL import Image
import benchmark as b

ROOT = b.ROOT
CAUSAL = ROOT / 'causal'
VARIANTS = {
    'baseline': ([], {}),
    'no_strokes': (['--no-detect-strokes'], {}),
    'no_boundary_solve': ([], {'INKVEC_BOPT': '0'}),
    'no_carve': ([], {'INKVEC_NO_CARVE': '1'}),
    'no_absorb': ([], {'INKVEC_NO_ABSORB': '1'}),
    'no_underlap': ([], {'INKVEC_UNDERLAP': '0'}),
    'lossy_on': (['--lossy', 'on'], {}),
    'fast': (['--mode', 'fast'], {}),
    'balanced': (['--mode', 'balanced'], {}),
}


def run(variants=None, all_cases=False, binary=None, suffix='initial'):
    corpus = json.loads((ROOT / 'corpus.json').read_text())
    names = {'ring', 'rotated_rectangle', 'lucide_cpu', 'circle', 'star', 'transparent', 'gradient'}
    cases = corpus if all_cases else [c for c in corpus if c['name'] in names]
    rows = []
    for variant in variants or list(VARIANTS):
        flags, overrides = VARIANTS[variant]
        for c in cases:
            out = CAUSAL / suffix / variant / (c['name'] + '.svg')
            out.parent.mkdir(parents=True, exist_ok=True)
            command = [str(binary or b.TEMP / 'target-inkvec/release/inkvec'), str(ROOT / 'inputs' / c['input']),
                       '-o', str(out), '--mode', 'quality', '--restore', 'off', '--sr', 'off'] + flags
            env = os.environ.copy()
            env.update(overrides, INKVEC_DIAG='json')
            p = subprocess.run(command, env=env, capture_output=True, timeout=60)
            out.with_suffix('.log').write_bytes(p.stdout + p.stderr)
            row = {'variant': variant, 'case': c['name'], 'command': command, 'overrides': overrides, 'returncode': p.returncode}
            if p.returncode == 0:
                hi = b.render(out, 1024)
                lo = hi.resize((128, 128), Image.Resampling.LANCZOS)
                lo.save(out.with_suffix('.png'))
                src = Image.open(ROOT / 'inputs' / c['input']).convert('RGBA')
                master = Image.open(ROOT / 'masters' / c['master'].replace('.svg', '.png')).convert('RGBA')
                row.update(fidelity=b.metrics(src, lo), geometry=b.metrics(master, hi),
                           topology=b.topology(hi), structure=b.structure(out))
            rows.append(row)
            print(variant, c['name'], round(row.get('fidelity', {}).get('mae_white_255', -1), 4), flush=True)
            (CAUSAL / (suffix + '-results.json')).write_text(json.dumps(rows, indent=2) + '\n')
    return rows


if __name__ == '__main__':
    run(sys.argv[1:] or None)
