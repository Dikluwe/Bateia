"""Experimental raster-fidelity guard around the color-aware Inkvec prototype.

Chooses a representation using the input raster only; it never reads the SVG master.
Requires the experimental color-speckle patch and an optional preserved baseline binary.
"""
import argparse
import hashlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

from PIL import Image
from benchmark import metrics


def choose(input_path, output_path, binary, baseline=None):
    source = Image.open(input_path).convert('RGBA')
    w, h = source.size
    scale = max(1, min(8, 1024 // max(w, h)))
    variants = [('color_aware', binary, [], {'INKVEC_EXPERIMENT_COLOR_SPECKLE': '1'}),
                ('color_no_strokes', binary, ['--no-detect-strokes'], {'INKVEC_EXPERIMENT_COLOR_SPECKLE': '1'})]
    if baseline:
        variants.insert(0, ('baseline', baseline, [], {}))
    receipt = {'input': str(input_path), 'source_sha256': hashlib.sha256(input_path.read_bytes()).hexdigest(),
               'criterion': 'mean of MAE over white and black; input raster only', 'candidates': []}
    with tempfile.TemporaryDirectory(prefix='inkvec-guard-') as td:
        scored = []
        for index, (name, executable, flags, overrides) in enumerate(variants):
            dest = pathlib.Path(td) / (name + '.svg')
            cmd = [str(executable), str(input_path), '-o', str(dest), '--mode', 'quality', '--restore', 'off', '--sr', 'off'] + flags
            env = os.environ.copy()
            for key in ['INKVEC_EXPERIMENT_COLOR_SPECKLE', 'INKVEC_EXPERIMENT_NO_EXTREMA']:
                env.pop(key, None)
            env.update(overrides)
            p = subprocess.run(cmd, env=env, capture_output=True, timeout=120)
            info = {'variant': name, 'binary_sha256': hashlib.sha256(executable.read_bytes()).hexdigest(),
                    'returncode': p.returncode, 'stderr': p.stderr.decode(errors='replace')}
            if p.returncode == 0:
                png = subprocess.run(['rsvg-convert', '-w', str(w * scale), '-h', str(h * scale), str(dest)],
                                     capture_output=True, check=True, timeout=60).stdout
                rendered = Image.open(io.BytesIO(png)).convert('RGBA').resize((w, h), Image.Resampling.LANCZOS)
                info['metrics'] = metrics(source, rendered)
                score = (info['metrics']['mae_white_255'] + info['metrics']['mae_black_255']) / 2
                info['score'] = score
                scored.append((score, index, name, dest))
            receipt['candidates'].append(info)
        if not scored:
            raise RuntimeError('Nenhuma variante produziu SVG válido')
        score, _, name, dest = min(scored)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dest, output_path)
        receipt.update(selected=name, score=score, output_sha256=hashlib.sha256(output_path.read_bytes()).hexdigest())
    output_path.with_suffix('.receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('input', type=pathlib.Path)
    ap.add_argument('output', type=pathlib.Path)
    ap.add_argument('--binary', type=pathlib.Path, default=pathlib.Path('/tmp/bateia-vector-bench/target-inkvec/release/inkvec'))
    ap.add_argument('--baseline', type=pathlib.Path, default=pathlib.Path('/tmp/bateia-vector-bench/inkvec-baseline'))
    args = ap.parse_args()
    receipt = choose(args.input.resolve(), args.output.resolve(), args.binary, args.baseline)
    print(json.dumps({'selected': receipt['selected'], 'score': receipt['score']}))
