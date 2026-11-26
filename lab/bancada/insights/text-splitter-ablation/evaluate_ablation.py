"""Independent measurements over frozen targets; no policy fitting or target generation."""
import argparse
import copy
import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import unicodedata

HERE = Path(__file__).resolve().parent


def load_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


OLD = load_file('ablation_frozen_measurements', HERE.parent / 'text-splitter-pilot/evaluate.py')
PILOT = load_file('ablation_frozen_pilot', HERE.parent / 'text-splitter-pilot/pilot.py')
FACTORS = ('segmentation', 'overlap', 'discard', 'ranking')
ARMS = tuple(itertools.product(('windows', 'splitter'), (0, 8), ('omit', 'rescue'), ('diversity', 'lexical')))
TRACE_IDS = frozenset(('0136-05', 'xerj-2026-11-08-12'))


def arm_key(options):
    return '/'.join(map(str, options))


def bridge(bridge_path, request, mode='baseline', spans=None):
    payload = dict(mode=mode, request=request, spans=spans or [], ranking='diversity')
    proc = subprocess.run([str(bridge_path)], input=json.dumps(payload, ensure_ascii=False).encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return json.loads(proc.stdout)


def key(card):
    return (card['source']['repository'], card['source']['commit'], card['reference']['path'])


def interval(card):
    return dict(repository=key(card)[0], commit=key(card)[1], path=key(card)[2], start_line=card['reference']['start_line'], end_line=card['reference']['end_line'])


def same_file(card, target):
    return key(card) == (target['repository'], target['commit'], target['path'])


def contains(card, target):
    ref = card['reference']
    return same_file(card, target) and ref['start_line'] <= target['start_line'] and ref['end_line'] >= target['end_line']


def words(text):
    # Match Go unicode.IsLetter/IsDigit and strings.ToLower; combining marks and
    # underscore delimit words. Do not use Python's broader \w category.
    out, run = set(), []
    for char in text.lower():
        if unicodedata.category(char).startswith('L') or unicodedata.category(char) == 'Nd':
            run.append(char)
        elif run:
            out.add(''.join(run)); run = []
    if run:
        out.add(''.join(run))
    return out


def score(card):
    return [len(card.get('matched_question_terms') or []), -len(card.get('familiar_substring_matches') or []), sum(len(w) >= 3 for w in words(card['reference']['excerpt']))]


def position(cards, winner):
    if winner is None:
        return None
    wanted = interval(winner)
    return next((i for i, c in enumerate(cards, 1) if interval(c) == wanted), None)


def trace_target(request, target, report):
    """First lost stage is determined by whole-target containment, never fragments."""
    candidates = [c for c in report['all_cards'] if contains(c, target)]
    winner = next((c for c in report['local_cards'] if same_file(c, target)), None)
    final = report['cards']
    global_position = position(report['global_order'], winner)
    final_position = position(final, winner)
    if not candidates:
        stage = 'segmentation'
    elif winner is None or not contains(winner, target):
        stage = 'local_ranking'
    elif not any(contains(c, target) for c in final):
        stage = 'global_ranking'
    else:
        stage = 'selected'
    return dict(target=copy.deepcopy(target), containing_candidates=[dict(span=interval(c), score=score(c)) for c in candidates], local_winner=None if winner is None else dict(span=interval(winner), score=score(winner)), global_position=global_position, final_position=final_position, first_loss=stage, target_file_selected=any(same_file(c, target) for c in final))


def measure_arm(request, targets, report, units=None):
    out = {}
    for field in ('cards', 'all_cards', 'local_cards', 'global_order'):
        measurement = OLD.measure(request, targets, dict(cards=report[field]), units)
        if measurement['invalid_card_indices']:
            raise ValueError('invalid integrity in ' + field + ': ' + str(measurement['invalid_card_indices']))
        out['final' if field == 'cards' else field] = measurement
    # Prefix, one winner per file and dedup are experimental contract invariants.
    if report['cards'] != report['global_order'][:len(report['cards'])]:
        raise ValueError('cards diverge from the global_order prefix')
    maximum = request.get('max_passages', 8) or 8
    if len(report['cards']) != min(maximum, len(report['global_order'])):
        raise ValueError('cards do not honor the final cap')
    for field in ('local_cards', 'global_order'):
        if len({key(c) for c in report[field]}) != len(report[field]):
            raise ValueError('multiple winners per file in ' + field)
    excerpts = [c['reference']['excerpt'] for c in report['global_order']]
    if len(excerpts) != len(set(excerpts)):
        raise ValueError('global_order contains duplicate excerpts')
    all_intervals = [interval(c) for c in report['all_cards']]
    for c in report['local_cards']:
        if interval(c) not in all_intervals:
            raise ValueError('local winner was not a candidate')
    local_intervals = [interval(c) for c in report['local_cards']]
    if any(interval(c) not in local_intervals for c in report['global_order']):
        raise ValueError('global winner was not local')
    out['diagnostics'] = copy.deepcopy(report.get('diagnostics', {}))
    return out


def selection(report):
    # IDs/method are intentionally experimental; all selection and source fields
    # remain independently comparable to the real baseline.
    return [dict(span=interval(c), excerpt=c['reference']['excerpt'], content_hash=c['reference']['content_hash'], kind=c['kind'], score=score(c)) for c in report['cards']]


def contrasts(rows):
    result = []
    for index, low, high, name in ((1, 0, 8, 'overlap8-0'), (2, 'omit', 'rescue', 'rescue-omit'), (3, 'diversity', 'lexical', 'lexical-diversity')):
        for options in ARMS:
            if options[index] != low:
                continue
            paired = list(options); paired[index] = high
            left, right = arm_key(options), arm_key(paired)
            groups = {'all': rows}
            for corpus in sorted({r['corpus'] for r in rows}):
                groups['corpus:' + corpus] = [r for r in rows if r['corpus'] == corpus]
            for group, rs in groups.items():
                delta = {metric: sum(r['arms'][right]['final'][metric] - r['arms'][left]['final'][metric] for r in rs) for metric in ('targets_covered', 'target_files_present', 'excerpt_bytes')}
                result.append(dict(factor=name, before=left, after=right, group=group, delta=delta))
    return result


def aggregate_diagnostics(diagnostics):
    """Sum numeric counters per corpus without rewriting textual limitations."""
    result = {}
    for name in sorted({k for d in diagnostics for k in d}):
        values = [d[name] for d in diagnostics if name in d]
        if all(type(value) in (int, float) for value in values):
            result[name] = sum(values)
        elif all(isinstance(value, dict) for value in values):
            result[name] = aggregate_diagnostics(values)
    return result


def evaluate(repo_root, bridge_path):
    adapter = load_file('ablation_adapter_for_measurement', HERE / 'ablation.py')
    # The original evaluator owns all labels, target validation and AST denominators.
    frozen = OLD.cases(repo_root)
    if len(frozen) != 14:
        raise ValueError('expected the fourteen frozen questions')
    rows = []
    old_bridge = os.environ.get('BATEIA_SPLITTER_BRIDGE', str(bridge_path))
    for case in frozen:
        request = copy.deepcopy(case['request'])
        before = copy.deepcopy(request)
        units = OLD.short_units(request)
        baseline = bridge(bridge_path, request)
        baseline_measure = OLD.measure(request, case['targets'], baseline, units)
        if baseline_measure['invalid_card_indices']:
            raise ValueError('baseline integrity failed: ' + case['id'])
        old_candidate = PILOT._bridge(old_bridge, 'candidate', request, PILOT.split_candidates(request)['spans'])
        row = {field: case[field] for field in ('id', 'corpus', 'stratum')}
        row.update(baseline=baseline_measure, arms={})
        for options in ARMS:
            name = arm_key(options)
            report = adapter.run_arm(request, bridge_path, *options)
            measured = measure_arm(request, case['targets'], report, units)
            if case['id'] in TRACE_IDS:
                measured['trace'] = [trace_target(request, target, report) for target in case['targets']]
            row['arms'][name] = measured
            if options == ('windows', 8, 'omit', 'diversity') and selection(report) != selection(baseline):
                raise ValueError('real baseline mismatch: ' + case['id'])
            if options == ('splitter', 0, 'omit', 'diversity'):
                if report['cards'] != old_candidate['cards']:
                    raise ValueError('previous candidate mismatch: ' + case['id'])
            if request != before:
                raise ValueError('adapter mutated request')
        rows.append(row)
    groups = {'all': rows}
    for corpus in sorted({r['corpus'] for r in rows}):
        groups['corpus:' + corpus] = [r for r in rows if r['corpus'] == corpus]
    grouped = {group: {arm_key(arm): {stage: OLD.aggregate([r['arms'][arm_key(arm)][stage] for r in rs]) for stage in ('final', 'all_cards', 'local_cards', 'global_order')} for arm in ARMS} for group, rs in groups.items()}
    for group, rs in groups.items():
        for arm in ARMS:
            name = arm_key(arm)
            grouped[group][name]['diagnostics'] = aggregate_diagnostics([r['arms'][name]['diagnostics'] for r in rs])
    return dict(status='measured', cases=rows, groups=grouped, contrasts=contrasts(rows), limitations=['Known small frozen sample; local diagnosis only, no promotion or generalization.', 'UTF-8 bytes are not tokens. Target coverage requires one whole containing card.', 'AST cut denominator remains intersecting card x eligible declaration pairs, including nested declarations.', 'Rescue measures representability loss, not semantic relevance; no target guides segmentation.', 'Splitter overlap adds boundary context while retaining original spans; this differs from windows construction and does not universally isolate segmentation.', 'Paired contrasts hold other factors fixed; interactions and construction differences prevent attribution to one universal cause.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', required=True)
    parser.add_argument('--bridge', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = evaluate(args.repo_root, args.bridge)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
