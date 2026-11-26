"""Fixed local lexical rarity pilot; admission and global ranking remain unchanged."""
import argparse
import copy
import importlib.util
import json
import math
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TARGETS = _load('local_selection_targets', HERE / 'targets.py')
ABLATION = _load('local_selection_ablation', HERE.parent / 'text-splitter-ablation/ablation.py')
METRICS = _load('local_selection_measurements', HERE.parent / 'text-splitter-ablation/evaluate_ablation.py')
ARMS = ('current', 'idf')
STAGES = ('final', 'all_cards', 'local_cards', 'global_order')
SCORING = ('document_count', 'term_document_frequency', 'term_weights', 'weight_scale')


def bridge(bridge_path, request, spans=None, mode='baseline', local_policy='current'):
    payload = dict(mode=mode, request=request, spans=[] if spans is None else spans,
                   ranking='diversity', local_policy=local_policy)
    proc = subprocess.run([str(bridge_path)],
                          input=json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8'),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return json.loads(proc.stdout)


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


def _local_scoring(report, target):
    winner_ids = {card['id'] for card in report['local_cards']}
    cards = sorted((c for c in report['all_cards'] if METRICS.same_file(c, target)),
                   key=lambda c: (c['reference']['start_line'], c['reference']['end_line']))
    return [dict(span=METRICS.interval(card), card_id=card['id'],
                 weighted_coverage=report['weighted_scores'][card['id']],
                 literal_score=METRICS.score(card), is_local_winner=card['id'] in winner_ids,
                 contains_target=METRICS.contains(card, target)) for card in cards]


def _scoring(report):
    scoring = {field: copy.deepcopy(report[field]) for field in SCORING}
    n = scoring['document_count']
    frequencies, weights = scoring['term_document_frequency'], scoring['term_weights']
    terms = report['question_terms']
    if (type(n) is not int or n < 0 or scoring['weight_scale'] != 1000000
            or set(frequencies) != set(terms) or set(weights) != set(terms)):
        raise ValueError('invalid scoring metadata')
    for term in terms:
        df, weight = frequencies[term], weights[term]
        if type(df) is not int or not 0 <= df <= n or type(weight) is not int or weight <= 0:
            raise ValueError('invalid term scoring metadata')
        expected = math.floor(1000000 * (1 + math.log((n + 1) / (df + 1))) + 0.5)
        if weight != expected:
            raise ValueError('invalid term weight')
    scores = report['weighted_scores']
    if set(scores) != {c['id'] for c in report['all_cards']}:
        raise ValueError('weighted_scores must cover all candidates')
    for card in report['all_cards']:
        expected = sum(weights[term] for term in set(card.get('matched_question_terms') or []))
        if type(scores[card['id']]) is not int or scores[card['id']] != expected:
            raise ValueError('invalid candidate weighted score')
    return scoring


def evaluate_cases(cases, bridge_path):
    """Validate the entire batch before admission; generate one shared set of spans."""
    before = copy.deepcopy(cases)
    TARGETS.validate(cases)
    if cases != before:
        raise ValueError('target validation mutated cases')
    rows = []
    for case in cases:
        request = copy.deepcopy(case['request'])
        targets = copy.deepcopy(case['targets'])
        pristine = copy.deepcopy(request)
        # The real baseline admits the request before any generation occurs.
        baseline = bridge(bridge_path, request)
        units = METRICS.OLD.short_units(request)
        measured_baseline = _baseline_measure(request, targets, baseline, units)
        generated = ABLATION.generate(request, 'windows', 8, 'omit')
        spans = copy.deepcopy(generated['spans'])
        pristine_spans = copy.deepcopy(spans)
        row = {k: case[k] for k in ('id', 'corpus', 'stratum')}
        row.update(baseline=measured_baseline, arms={})
        current = None
        for name in ARMS:
            report = bridge(bridge_path, request, spans=spans, mode='candidate', local_policy=name)
            if report.get('local_policy') != name:
                raise ValueError('bridge returned another local policy')
            report['diagnostics'] = copy.deepcopy(generated.get('diagnostics', {}))
            measured = METRICS.measure_arm(request, targets, report, units)
            measured['scoring'] = _scoring(report)
            measured['trace'] = [METRICS.trace_target(request, target, report) for target in targets]
            measured['diversity'] = _diversity(report['cards'])
            if len(targets) != 1:
                raise ValueError('local pilot requires one target per case')
            measured['local_scoring'] = _local_scoring(report, targets[0])
            if name == 'current':
                if (METRICS.selection(report) != METRICS.selection(baseline)
                        or _comparable_cards(report) != _comparable_cards(baseline)):
                    raise ValueError('real baseline mismatch: ' + case['id'])
                current = copy.deepcopy(report)
            elif (report['all_cards'] != current['all_cards']
                  or report['weighted_scores'] != current['weighted_scores']
                  or any(report[field] != current[field] for field in SCORING)
                  or report['question_terms'] != current['question_terms']
                  or report['familiar_approaches'] != current['familiar_approaches']):
                raise ValueError('local policies changed shared candidates or scoring')
            if request != pristine or cases != before or spans != pristine_spans:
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
    pair = dict(wins=[], losses=[], ties=[], targets_delta=0,
                local_targets_delta=0, excerpt_bytes_delta=0)
    for row in rows:
        current = row['arms']['current']['final']
        candidate = row['arms']['idf']['final']
        delta = candidate['targets_covered'] - current['targets_covered']
        pair['wins' if delta > 0 else 'losses' if delta < 0 else 'ties'].append(row['id'])
        pair['targets_delta'] += delta
        pair['local_targets_delta'] += (row['arms']['idf']['local_cards']['targets_covered']
                                        - row['arms']['current']['local_cards']['targets_covered'])
        pair['excerpt_bytes_delta'] += candidate['excerpt_bytes'] - current['excerpt_bytes']
    final = groups['all']['idf']['final']
    cuts, baseline_cuts = final['short_unit_cut_rate'], baseline['short_unit_cut_rate']
    integrity = _perfect_integrity([r['baseline'] for r in rows]) and all(
        _perfect_integrity([r['arms'][name][stage] for r in rows for stage in STAGES])
        for name in ARMS)
    per_corpus = all(groups[group]['idf']['final']['targets_covered']
                     >= groups[group]['current']['final']['targets_covered']
                     for group in groups if group.startswith('corpus:'))
    byte_denominator = baseline['excerpt_bytes']
    extend = (pair['targets_delta'] > 0 and pair['local_targets_delta'] >= 0
              and per_corpus and integrity and _known_number(cuts)
              and _known_number(baseline_cuts) and cuts <= baseline_cuts
              and byte_denominator > 0 and final['excerpt_bytes'] * 10 <= byte_denominator * 11)
    return dict(status='measured', cases=copy.deepcopy(rows), groups=groups,
                pairs=pair, advisory='extend_pilot' if extend else 'keep_current', limitations=[
                    'Small manually selected sample in known corpora; no repository-independent holdout, semantic novelty, significance or generalization is established.',
                    'Lexical rarity is a property of the supplied readable documents, not semantic relevance or usefulness.',
                    'UTF-8 excerpt bytes are not tokens; coverage requires one whole containing card.',
                    'AST cut denominators remain intersecting card x eligible short declaration pairs, including nested declarations. Missing denominators are Unknown.',
                    'Stage counts and diversity totals sum responses across questions; repeated source opportunities are not unique source counts.',
                    'Advisory authorizes further investigation only, never production promotion.',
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
