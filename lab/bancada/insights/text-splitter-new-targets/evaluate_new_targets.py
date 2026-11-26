"""Prospective, fixed-policy retrieval measurements on manually frozen new targets."""
import argparse
import copy
import importlib.util
import json
import math
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TARGETS = _load('new_targets_labels', HERE / 'targets.py')
ABLATION = _load('new_targets_ablation', HERE.parent / 'text-splitter-ablation/ablation.py')
METRICS = _load('new_targets_measurements', HERE.parent / 'text-splitter-ablation/evaluate_ablation.py')
ARMS = {
    'current_windows': ('windows', 8, 'omit', 'diversity'),
    'splitter_overlap': ('splitter', 8, 'omit', 'diversity'),
    'splitter_lexical': ('splitter', 0, 'omit', 'lexical'),
}
STAGES = ('final', 'all_cards', 'local_cards', 'global_order')
CANDIDATES = ('splitter_overlap', 'splitter_lexical')


def _diversity(cards):
    return dict(repositories=len({c['source']['repository'].lower() for c in cards}),
                kinds=len({c['kind'] for c in cards}))


def _comparable_cards(report):
    # The experimental adapter changes only these card metadata fields.
    return [{k: v for k, v in card.items() if k not in {'id', 'method'}}
            for card in report['cards']]


def _baseline_measure(request, targets, report, units):
    measurement = METRICS.OLD.measure(request, targets, report, units)
    if measurement['invalid_card_indices']:
        raise ValueError('baseline integrity failed')
    cards = report['cards']
    if len(cards) > 8 or len({METRICS.key(c) for c in cards}) != len(cards):
        raise ValueError('baseline violates cap or one winner per file')
    excerpts = [c['reference']['excerpt'] for c in cards]
    if len(excerpts) != len(set(excerpts)):
        raise ValueError('baseline contains duplicate excerpts')
    return measurement


def evaluate_cases(cases, bridge_path):
    """Validate the complete frozen batch before making any execution call."""
    before = copy.deepcopy(cases)
    TARGETS.validate(cases)
    if cases != before:
        raise ValueError('target validation mutated cases')
    rows = []
    for case in cases:
        request = copy.deepcopy(case['request'])
        targets = copy.deepcopy(case['targets'])
        pristine = copy.deepcopy(request)
        units = METRICS.OLD.short_units(request)
        baseline = METRICS.bridge(bridge_path, request)
        measured_baseline = _baseline_measure(request, targets, baseline, units)
        if request != pristine:
            raise ValueError('baseline mutated request')
        row = {k: case[k] for k in ('id', 'corpus', 'stratum')}
        row.update(baseline=measured_baseline, arms={})
        for name, options in ARMS.items():
            report = ABLATION.run_arm(request, bridge_path, *options)
            measured = METRICS.measure_arm(request, targets, report, units)
            measured['trace'] = [METRICS.trace_target(request, target, report)
                                 for target in targets]
            measured['diversity'] = _diversity(report['cards'])
            if name == 'current_windows':
                if (METRICS.selection(report) != METRICS.selection(baseline)
                        or _comparable_cards(report) != _comparable_cards(baseline)):
                    raise ValueError('real baseline mismatch: ' + case['id'])
            if request != pristine or cases != before:
                raise ValueError('evaluation mutated input')
            row['arms'][name] = measured
        rows.append(row)
    return rows


def evaluate(repo_root, bridge_path):
    return summarize(evaluate_cases(TARGETS.cases(repo_root), bridge_path))


def _aggregate(measurements):
    result = METRICS.OLD.aggregate(measurements)
    for field in ('integrity_rate', 'short_unit_cut_rate'):
        if result[field] is None:
            result[field] = 'Unknown'
    return result


def _known_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _perfect_integrity(measurements):
    # Empty stages have no integrity denominator and cannot justify an extension.
    return all(m.get('cards', 0) > 0 and m.get('valid_cards') == m['cards']
               and m.get('integrity_rate') == 1 and not m.get('invalid_card_indices')
               for m in measurements)


def summarize(rows):
    """Aggregate response opportunities, never present repeated sources as unique."""
    if not rows:
        raise ValueError('cannot summarize an empty evaluation')
    ids = [r['id'] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate result IDs')
    subsets = {'all': rows}
    for field in ('corpus', 'stratum'):
        for value in sorted({r[field] for r in rows}):
            subsets[field + ':' + value] = [r for r in rows if r[field] == value]
    groups = {}
    for group, subset in subsets.items():
        groups[group] = {}
        for arm in ARMS:
            result = {stage: _aggregate([r['arms'][arm][stage] for r in subset])
                      for stage in STAGES}
            repos = sum(r['arms'][arm]['diversity']['repositories'] for r in subset)
            kinds = sum(r['arms'][arm]['diversity']['kinds'] for r in subset)
            result['diversity'] = dict(repository_total=repos, kind_total=kinds,
                                       responses=len(subset), repository_mean=repos / len(subset),
                                       kind_mean=kinds / len(subset))
            groups[group][arm] = result
    baseline = _aggregate([r['baseline'] for r in rows])
    pairs, advisory = {}, {}
    for arm in CANDIDATES:
        pair = dict(wins=[], losses=[], ties=[], targets_delta=0, excerpt_bytes_delta=0)
        for row in rows:
            current = row['arms']['current_windows']['final']
            candidate = row['arms'][arm]['final']
            delta = candidate['targets_covered'] - current['targets_covered']
            pair['wins' if delta > 0 else 'losses' if delta < 0 else 'ties'].append(row['id'])
            pair['targets_delta'] += delta
            pair['excerpt_bytes_delta'] += candidate['excerpt_bytes'] - current['excerpt_bytes']
        pairs[arm] = pair
        final = groups['all'][arm]['final']
        cuts = final['short_unit_cut_rate']
        baseline_cuts = baseline['short_unit_cut_rate']
        integrity = _perfect_integrity([r['baseline'] for r in rows]) and all(
            _perfect_integrity([r['arms'][name][stage] for r in rows for stage in STAGES])
            for name in ARMS)
        byte_denominator = baseline['excerpt_bytes']
        extend = (final['targets_covered'] > baseline['targets_covered'] and integrity
                  and _known_number(cuts) and _known_number(baseline_cuts)
                  and cuts <= baseline_cuts and byte_denominator > 0
                  and final['excerpt_bytes'] * 10 <= byte_denominator * 11)
        advisory[arm] = 'extend_pilot' if extend else 'keep_current'
    return dict(status='measured', cases=copy.deepcopy(rows), groups=groups,
                pairs=pairs, advisory=advisory, limitations=[
                    'Small manually selected sample in two known corpora and repositories; new targets do not establish repository-independent holdout, semantic novelty, statistical significance or generalization.',
                    'UTF-8 excerpt bytes are not tokens; coverage requires one whole containing card and does not validate semantic relevance or usefulness.',
                    'Splitter overlap is a boundary supplement from the previous ablation, not native library overlap.',
                    'AST cut denominators are intersecting card x eligible short declaration pairs, including nested declarations. Missing denominators are Unknown.',
                    'Stage counts, AST opportunities and diversity totals sum responses across questions; repeated source opportunities and omitted source lines are not unique source counts.',
                    'Advisories authorize only further investigation, never production promotion.',
                ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', required=True)
    parser.add_argument('--bridge', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if os.path.lexists(output):
        raise FileExistsError('output must be a new file: ' + str(output))
    result = evaluate(args.repo_root, args.bridge)
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    # Exclusive creation also rejects a file or symlink created during evaluation.
    with output.open('x', encoding='utf-8') as stream:
        try:
            stream.write(payload)
        except BaseException:
            output.unlink()
            raise


if __name__ == '__main__':
    main()
