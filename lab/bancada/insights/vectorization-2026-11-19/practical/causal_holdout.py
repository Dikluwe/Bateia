"""New icons and new sampling pipelines, kept outside the diagnosis corpus."""
import json
import os
import pathlib
import subprocess
import xml.etree.ElementTree as ET

from PIL import Image
import benchmark as b

ROOT = b.ROOT / 'causal' / 'holdout'


def prepare():
    manifest = []
    for source in sorted((ROOT / 'sources').glob('*.svg')):
        tree = ET.fromstring(source.read_text())
        body = ''.join(ET.tostring(el, encoding='unicode') for el in tree)
        master = ROOT / 'masters' / source.name
        master.parent.mkdir(exist_ok=True)
        master.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24">'
                          '<rect width="24" height="24" fill="white"/>'
                          '<g fill="none" stroke="#1b3555" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
                          + body + '</g></svg>')
        high = b.render(master, 1024)
        high.save(master.with_suffix('.png'))
        for size in [128, 256]:
            for resampler in ['direct', 'lanczos']:
                name = f'{source.stem}-{size}-{resampler}'
                image = b.render(master, size) if resampler == 'direct' else high.resize((size, size), Image.Resampling.LANCZOS)
                inp = ROOT / 'inputs' / (name + '.png')
                inp.parent.mkdir(exist_ok=True)
                image.save(inp)
                manifest.append({'name': name, 'input': str(inp), 'master': str(master), 'size': size, 'sampling': resampler})
    (ROOT / 'corpus.json').write_text(json.dumps(manifest, indent=2) + '\n')


def run(variants=None, append=False):
    rows = json.loads((ROOT / 'results.json').read_text()) if append else []
    for variant in variants or ['baseline', 'color_aware']:
        binary = b.TEMP / ('inkvec-baseline' if variant == 'baseline' else 'target-inkvec/release/inkvec')
        for c in json.loads((ROOT / 'corpus.json').read_text()):
            out = ROOT / 'outputs' / variant / (c['name'] + '.svg')
            out.parent.mkdir(parents=True, exist_ok=True)
            cmd = [str(binary), c['input'], '-o', str(out), '--mode', 'quality', '--restore', 'off', '--sr', 'off']
            env = os.environ.copy()
            if variant == 'color_aware':
                env['INKVEC_EXPERIMENT_COLOR_SPECKLE'] = '1'
            elif variant == 'color_no_strokes':
                env['INKVEC_EXPERIMENT_COLOR_SPECKLE'] = '1'
                cmd.append('--no-detect-strokes')
            p = subprocess.run(cmd, env=env, capture_output=True, timeout=90)
            out.with_suffix('.log').write_bytes(p.stdout + p.stderr)
            row = {'variant': variant, 'case': c['name'], 'returncode': p.returncode, 'command': cmd}
            if p.returncode == 0:
                hi = b.render(out, 1024)
                lo = hi.resize((c['size'], c['size']), Image.Resampling.LANCZOS)
                lo.save(out.with_suffix('.png'))
                target = Image.open(c['input']).convert('RGBA')
                master = Image.open(pathlib.Path(c['master']).with_suffix('.png')).convert('RGBA')
                row.update(fidelity=b.metrics(target, lo), geometry=b.metrics(master, hi),
                           topology=b.topology(hi), topology_master=b.topology(master))
            rows.append(row)
            print(variant, c['name'], round(row.get('fidelity', {}).get('mae_white_255', -1), 4), flush=True)
            (ROOT / 'results.json').write_text(json.dumps(rows, indent=2) + '\n')


if __name__ == '__main__':
    prepare()
    run()
