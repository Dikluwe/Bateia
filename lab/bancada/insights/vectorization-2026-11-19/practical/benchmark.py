"""Common corpus, renderer and metrics. Run from any cwd; external engines stay in /tmp."""
import argparse
import hashlib
import io
import json
import math
import pathlib
import re
import statistics
import subprocess
import time
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent
TEMP = pathlib.Path('/tmp/bateia-vector-bench')


def render(path, size):
    p = subprocess.run(['rsvg-convert', '-w', str(size), '-h', str(size), str(path)],
                       capture_output=True, check=True, timeout=30)
    return Image.open(io.BytesIO(p.stdout)).convert('RGBA')


def prepare():
    for d in ['inputs', 'masters', 'rendered', 'outputs', 'logs']:
        (ROOT / d).mkdir(exist_ok=True)
    star = ' '.join(f'{64 + (46 if i % 2 == 0 else 20)*math.sin(i*math.pi/5):.5f},'
                    f'{64 - (46 if i % 2 == 0 else 20)*math.cos(i*math.pi/5):.5f}' for i in range(10))
    cases = {
        'circle': '<circle cx="63.37" cy="64.21" r="39.43" fill="#1769aa"/>',
        'ring': '<path fill="#202c48" fill-rule="evenodd" d="M109 64a45 45 0 1 0-90 0a45 45 0 1 0 90 0M99 64a35 35 0 1 1-70 0a35 35 0 1 1 70 0"/>',
        'star': f'<polygon points="{star}" fill="#cb2840"/>',
        'rotated_rectangle': '<rect x="26.3" y="39.7" width="75.4" height="48.6" transform="rotate(27 64 64)" fill="#18374d"/>',
        'three_color_junction': '<path fill="#c73342" d="M15 15h49v49L15 110Z"/><path fill="#2173b5" d="M64 15h49v95L64 64Z"/><path fill="#e6ac26" d="M15 110 64 64 113 110Z"/>',
        'occluded_circle': '<circle cx="52" cy="65" r="39" fill="#dc364e"/><rect x="62" y="20" width="49" height="81" fill="#206abb"/>',
        'thin_gap': '<rect x="18" y="26" width="45.6" height="76" rx="3" fill="#293747"/><rect x="64.4" y="26" width="45.6" height="76" rx="3" fill="#293747"/>',
        'thin_strokes': '<path d="M17 29H111M17 47H111M17 65H111M17 83H111M17 101H111" fill="none" stroke="#142d3e" stroke-width="0.8"/>',
        'organic': '<path d="M15 65C8 8 66 14 78 26C96 5 123 45 108 64C125 95 90 119 67 102C29 124 8 96 15 65Z" fill="#237951"/>',
        'gradient': '<defs><linearGradient id="g"><stop stop-color="#e52d47"/><stop offset="1" stop-color="#1553c4"/></linearGradient></defs><rect x="14" y="20" width="100" height="88" rx="15" fill="url(#g)"/>',
        'transparent': '<circle cx="51" cy="63" r="37" fill="#df2940" fill-opacity="0.6"/><rect x="60" y="24" width="48" height="80" rx="9" fill="#1567c9" fill-opacity="0.55"/>',
        'wordmark': '<text x="8" y="78" font-family="DejaVu Sans" font-size="32" font-weight="bold" fill="#283e65">Bateia</text>',
    }
    manifest = []
    for name, body in cases.items():
        bg = '' if name == 'transparent' else '<rect width="128" height="128" fill="white"/>'
        path = ROOT / 'masters' / (name + '.svg')
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">{bg}{body}</svg>')
        high = render(path, 1024)
        high.save(ROOT / 'masters' / (name + '.png'))
        image = high.resize((128, 128), Image.Resampling.LANCZOS)
        image.save(ROOT / 'inputs' / (name + '.png'))
        manifest.append({'name': name, 'input': name + '.png', 'master': name + '.svg', 'category': 'synthetic'})
    for base in ['three_color_junction', 'wordmark']:
        name = base + '_jpeg'
        image = Image.open(ROOT / 'inputs' / (base + '.png')).convert('RGB')
        image.save(ROOT / 'inputs' / (name + '.jpg'), quality=35, subsampling=2)
        manifest.append({'name': name, 'input': name + '.jpg', 'master': base + '.svg', 'category': 'degraded'})
    for icon in ['bird', 'cpu']:
        source = ROOT / 'external' / 'icons' / (icon + '.svg')
        if not source.exists():
            continue
        tree = ET.fromstring(source.read_text())
        body = ''.join(ET.tostring(el, encoding='unicode') for el in tree)
        name = 'lucide_' + icon
        # Preserve original stroke geometry, add a white background and known color.
        path = ROOT / 'masters' / (name + '.svg')
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 24 24">'
                        '<rect width="24" height="24" fill="white"/>'
                        '<g fill="none" stroke="#1b3555" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
                        + body + '</g></svg>')
        high = render(path, 1024)
        high.save(ROOT / 'masters' / (name + '.png'))
        high.resize((128, 128), Image.Resampling.LANCZOS).save(ROOT / 'inputs' / (name + '.png'))
        manifest.append({'name': name, 'input': name + '.png', 'master': name + '.svg', 'category': 'external-icon'})
    # Freeze decoded input too: every engine sees precisely these same pixels.
    for c in manifest:
        image = Image.open(ROOT / 'inputs' / c['input']).convert('RGBA')
        c['sha256'] = hashlib.sha256((ROOT / 'inputs' / c['input']).read_bytes()).hexdigest()
        (ROOT / 'inputs' / (c['name'] + '.rgba')).write_bytes(image.tobytes())
    (ROOT / 'corpus.json').write_text(json.dumps(manifest, indent=2) + '\n')


def composite(image, background):
    a = np.asarray(image.convert('RGBA'), dtype=float) / 255
    return a[:, :, :3] * a[:, :, 3:4] + background * (1 - a[:, :, 3:4])


def metrics(ref, image):
    err = composite(ref, 1) - composite(image, 1)
    mse = float(np.mean(err ** 2))
    return {'mae_white_255': float(np.mean(np.abs(err)) * 255),
            'mae_black_255': float(np.mean(np.abs(composite(ref, 0) - composite(image, 0))) * 255),
            'psnr_white_db': -10 * math.log10(max(mse, 1e-15)),
            'alpha_mae_255': float(np.mean(np.abs(np.asarray(ref)[:, :, 3].astype(float) - np.asarray(image)[:, :, 3].astype(float))))}


def topology(image):
    mask = np.max(1 - composite(image, 1), axis=2) > 0.125
    _, components = ndimage.label(mask)
    labels, backgrounds = ndimage.label(~mask, structure=np.ones((3, 3)))
    outside = set(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])) - {0}
    return {'foreground_components': int(components), 'holes': int(backgrounds - len(outside))}


def audit():
    cases = {c['name']: c for c in json.loads((ROOT / 'corpus.json').read_text())}
    rows = json.loads((ROOT / 'results.json').read_text())
    for row in rows:
        if row['errors']:
            continue
        c = cases[row['case']]
        high = render(ROOT / 'outputs' / row['engine'] / (row['case'] + '.svg'), 1024)
        master = Image.open(ROOT / 'masters' / (c['master'].replace('.svg', '.png'))).convert('RGBA')
        row['topology_master_1024'] = topology(master)
        row['topology_output_1024'] = topology(high)
    (ROOT / 'results.json').write_text(json.dumps(rows, indent=2) + '\n')


def structure(path):
    root = ET.parse(path).getroot()
    counts = {}
    commands = 0
    for el in root.iter():
        name = el.tag.split('}')[-1]
        counts[name] = counts.get(name, 0) + 1
        if name == 'path':
            commands += len(re.findall(r'[MmLlHhVvCcSsQqTtAaZz]', el.get('d', '')))
    return {'elements': counts, 'path_commands': commands, 'svg_bytes': path.stat().st_size}


def run():
    cases = json.loads((ROOT / 'corpus.json').read_text())
    rows = []
    for engine in ['inkvec', 'open-vectorizer', 'trazor-default', 'trazor-cutout']:
        for c in cases:
            output = ROOT / 'outputs' / engine / (c['name'] + '.svg')
            output.parent.mkdir(exist_ok=True)
            inp = ROOT / 'inputs' / c['input']
            if engine == 'inkvec':
                cmd = [str(TEMP / 'target-inkvec/release/inkvec'), str(inp), '-o', str(output), '--mode', 'quality', '--restore', 'off', '--sr', 'off']
                cwd = TEMP
            elif engine == 'open-vectorizer':
                cmd = [str(TEMP / 'target-open/release/png2svg-cli'), str(inp), '-o', str(output)]
                cwd = TEMP
            else:
                cmd = ['node', '--import', 'tsx', str(TEMP / 'trazor/bateia-runner.ts'),
                       str(ROOT / 'inputs' / (c['name'] + '.rgba')), str(output), engine]
                cwd = TEMP / 'trazor'
            times, hashes, errors = [], [], []
            for repeat in range(3):
                t = time.perf_counter()
                try:
                    p = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=60)
                    times.append((time.perf_counter() - t) * 1000)
                    (ROOT / 'logs' / f'{engine}-{c["name"]}-{repeat}.txt').write_bytes(p.stdout + p.stderr)
                    if p.returncode != 0:
                        errors.append(f'exit={p.returncode}')
                        break
                    hashes.append(hashlib.sha256(output.read_bytes()).hexdigest())
                except Exception as e:
                    errors.append(str(e))
                    break
            row = {'engine': engine, 'case': c['name'], 'category': c['category'], 'command': cmd,
                   'wall_ms': times, 'errors': errors, 'deterministic_3_runs': len(hashes) == 3 and len(set(hashes)) == 1}
            if not errors:
                try:
                    # Same supersampled renderer and downsampler for input and output.
                    rendered_high = render(output, 1024)
                    rendered = rendered_high.resize((128, 128), Image.Resampling.LANCZOS)
                    target = Image.open(inp).convert('RGBA')
                    master = Image.open(ROOT / 'masters' / (c['master'].replace('.svg', '.png'))).convert('RGBA')
                    rendered.save(ROOT / 'rendered' / f'{engine}-{c["name"]}.png')
                    row.update(structure(output), fidelity=metrics(target, rendered), geometry=metrics(master, rendered_high),
                               topology_input=topology(target), topology_output=topology(rendered),
                               median_wall_ms=statistics.median(times))
                except Exception as e:
                    row['errors'].append(str(e))
            rows.append(row)
            print(engine, c['name'], round(row.get('fidelity', {}).get('mae_white_255', -1), 3), row['errors'], flush=True)
            (ROOT / 'results.json').write_text(json.dumps(rows, indent=2) + '\n')


def sheet():
    cases = json.loads((ROOT / 'corpus.json').read_text())
    engines = ['inkvec', 'open-vectorizer', 'trazor-default', 'trazor-cutout']
    w, h = 190, 170
    canvas = Image.new('RGB', (w * 5, h * len(cases) + 35), '#e9edf1')
    d = ImageDraw.Draw(canvas)
    for j, label in enumerate(['Input'] + engines):
        d.text((j * w + 5, 8), label, fill='black')
    for i, c in enumerate(cases):
        files = [ROOT / 'inputs' / c['input']] + [ROOT / 'rendered' / f'{e}-{c["name"]}.png' for e in engines]
        for j, p in enumerate(files):
            if p.exists():
                im = Image.open(p).convert('RGBA')
                bg = Image.new('RGBA', im.size, 'white')
                im = Image.alpha_composite(bg, im).convert('RGB')
                canvas.paste(im, (j * w + 26, i * h + 35))
            d.text((j * w + 5, i * h + 166), c['name'], fill='black')
    canvas.save(ROOT / 'comparison.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['prepare', 'run', 'sheet', 'audit'])
    a = parser.parse_args()
    {'prepare': prepare, 'run': run, 'sheet': sheet, 'audit': audit}[a.action]()
