"""Run one guided, bounded review cycle through the existing offline CLI.

No new product review engine. Do not rerun this cycle during the same delivery.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from jsonschema import Draft202012Validator

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
HISTORY = ROOT / 'lab/bancada/insights/directed-context-offline-implementation'
PROTOCOL = ROOT / '00_nucleo/experimentos/ensaiar-review-alternatives-normalizador-2026-11-16.md'
AUDITOR = ROOT / 'lab/bancada/insights/directed-context-offline-checkpoint-queue/run.py'
SCHEMA = ROOT / 'lab/bancada/insights/directed-context-offline-spec/schema.json'
PATH = '01_core/usecase/insight_exploration.go'
SYMBOL = 'normalizeInsightExploration'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def excerpts(context):
    return (context['header']['seed']['excerpts'] if context['header']['seed'] else []) + [x for r in context['rounds'] for x in r['excerpts_added']]


def inspect_delivered_unit(report):
    """Literal evidence check for this known case; not a semantic classifier."""
    scopes = (report['context']['header']['seed']['scopes'] if report['context']['header']['seed'] else []) + [s for r in report['context']['rounds'] for s in r['scopes_added']]
    scope = next((s for s in scopes if s['path'] == PATH and s['name'] == SYMBOL), None)
    if scope is None:
        return {'unit_located': False, 'unit_complete': False, 'condition_delivered': False, 'scope_id': None, 'evidence': []}
    coverage = next(x for x in report['scope_coverage'] if x['scope_id'] == scope['id'])
    delivered = {}
    for x in excerpts(report['context']):
        if x['path'] != PATH:
            continue
        for index, line in enumerate(x['text'].splitlines(keepends=True)):
            physical = x['start_line'] + index
            if scope['start_line'] <= physical <= scope['end_line']:
                delivered[physical] = (line, x['id'])
    matches = []
    for line in sorted(delivered):
        value, ref = delivered[line]
        if value.strip() == 'if request.AlgorithmIdeas {' and line + 1 in delivered and delivered[line + 1][0].strip() == 'request.ReviewAlternatives = true':
            matches.append({'excerpt_id': ref, 'start_line': line, 'end_line': line + 2,
                            'text': ''.join(delivered[n][0] for n in range(line, line + 3) if n in delivered)})
    complete = coverage['state'] == 'COMPLETE'
    return {'unit_located': True, 'scope_id': scope['id'], 'start_line': scope['start_line'], 'end_line': scope['end_line'],
            'unit_complete': complete, 'condition_delivered': bool(matches), 'evidence': matches,
            'assessment_scope': 'The supplied normalizer, not an exhaustive inventory of all entry points or dynamic effects.'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--binary', default='/tmp/bateia-review-normalizer-cycle')
    args = ap.parse_args()
    assert not (HERE / 'measurement.json').exists() and not list(HERE.glob('call-*-report.json')), 'This output is write-once.'
    def save(name, value):
        with (HERE / name).open('x') as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write('\n')
    spec = importlib.util.spec_from_file_location('offline_evidence_auditor', AUDITOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # imports the auditor, never its experiment main
    audit = module.audit
    prior_request = json.loads((HISTORY / '02-read-request.json').read_text())
    prior = json.loads((HISTORY / '02-read-report.json').read_text())
    validator = Draft202012Validator(json.loads(SCHEMA.read_text()))
    validator.validate(prior_request)
    validator.validate(prior)
    assert len(prior['context']['rounds']) == 2 and len(excerpts(prior['context'])) == 2
    assert sum(len(x['text'].encode()) for x in excerpts(prior['context'])) == 4283
    assert any('request, err := normalizeInsightExploration(request)' in x['text'] for x in excerpts(prior['context']))
    assert not any('func normalizeInsightExploration(' in x['text'] for x in excerpts(prior['context']))
    repo = prior_request['source']['repository']
    for file in prior_request['source']['files']:
        raw = subprocess.check_output(['git', 'show', repo['commit'] + ':' + file['path']], cwd=ROOT)
        assert raw == file['content'].encode() and sha(raw) == file['content_sha256']
    plan = {'max_retrieval_calls': 2, 'max_additional_payload_bytes': 4096, 'first_call_limit': 2048,
            'second_call_limit_rule': 'min(4096 - actual new bytes delivered, remaining immutable offline session bytes)',
            'max_new_excerpts_per_call': 4, 'parse_bytes_per_call': 65536, 'ast_nodes_per_call': 10000,
            'root_context_id': prior['context']['id'], 'question': prior_request['intent']['question'],
            'first_target': {'kind': 'symbol', 'path': PATH, 'name': SYMBOL, 'receiver': None},
            'completion': 'Deliver the normalizer definition and the condition that sets ReviewAlternatives; evaluate only the supplied code path.',
            'stop': 'Sufficient evidence, missing/unresolved target, integrity/work/session failure, or exhaustion of two calls/4096 new bytes.',
            'no_hidden_retry_or_new_sources': True}
    save('plan.json', plan)
    paths = [Path(__file__).resolve(), PROTOCOL, AUDITOR, SCHEMA, HISTORY / '02-read-request.json',
             HISTORY / '02-read-report.json', HERE / 'plan.json', Path(args.binary).resolve()]
    frozen = [{'path': str(p), 'sha256': sha(p.read_bytes())} for p in paths]
    save('exante-sha256.json', frozen)
    assessment_parent = None
    def assessment(name, context, decision, reason, evidence, call_count, spent, observation):
        nonlocal assessment_parent
        value = {'kind': 'lab-agent-assessment-not-product-schema', 'basis_context_id': context['id'],
                 'parent_assessment_sha256': assessment_parent, 'author': 'Codex; same agent as experiment curator',
                 'decision': decision, 'reason': reason, 'evidence': evidence, 'retrieval_calls_used': call_count,
                 'additional_payload_used': spent, 'remaining_calls': 2 - call_count, 'remaining_payload': 4096 - spent,
                 'literal_observation': observation, 'scope': 'Local normalizer gap; not all callers or effectiveness of ReviewAlternatives.'}
        save(name, value)
        assessment_parent = sha((HERE / name).read_bytes())
        return value
    old = excerpts(prior['context'])
    collector = next(x for x in old if x['path'].endswith('insight_collection.go'))
    branch = next(x for x in old if x['path'] == PATH)
    assessment('assessment-00-gap.json', prior['context'], 'NEED_SCOPE_EXTENSION',
               'The delivered collector calls normalizeInsightExploration, but no delivered definition explains normalization conditions.',
               [{'excerpt_id': collector['id'], 'supports': 'The collector forces review and invokes the normalizer.'},
                {'excerpt_id': branch['id'], 'supports': 'The consumer adds within-source alternatives, coverage review and instructions.'}],
               0, 0, inspect_delivered_unit(prior))
    rows = []
    spent = 0
    current = prior
    base_context = copy.deepcopy(prior['context'])
    def invoke(request):
        nonlocal current, spent
        assert len(rows) < 2 and request['budget']['additional_bytes'] <= 4096 - spent
        assert request['previous'] == current['context'] and request['seed'] is None
        assert request['session_limits'] == base_context['header']['session_limits']
        index = len(rows) + 1
        label = f'call-{index:02d}'
        validator.validate(request)
        save(label + '-request.json', request)
        run = subprocess.run([args.binary, 'idea', 'insights', 'deepen', '--input', str(HERE / (label + '-request.json'))],
                             cwd=ROOT, capture_output=True, timeout=30)
        if run.returncode:
            save(label + '-error.json', {'returncode': run.returncode, 'stderr': run.stderr.decode(),
                                        'previous_context_preserved': True, 'research_call_counts_even_on_error': True})
            raise RuntimeError('Offline request rejected; stop without retry.')
        report = json.loads(run.stdout, object_pairs_hook=module.no_duplicate_keys)
        validator.validate(report)
        audit(request, report, run.stdout)
        with (HERE / (label + '-report.json')).open('xb') as f:
            f.write(run.stdout)
        spent += report['costs']['new_excerpt_bytes']
        assert spent <= 4096
        context = report['context']
        assert context['header'] == base_context['header'] and context['rounds'][:2] == base_context['rounds']
        assert excerpts(context)[:len(old)] == old
        obs = inspect_delivered_unit(report)
        sufficient = obs['unit_complete'] and obs['condition_delivered']
        decision = 'SUFFICIENT_LOCAL_GAP' if sufficient else 'NEED_CONTEXT'
        reason = 'The delivered whole definition shows the normalization condition and assignment.' if sufficient else 'Locating a scope did not deliver the condition; metadata is not evidence of its body.'
        if not sufficient and (index == 2 or report['execution_state'] == 'LIMIT_REACHED' or not obs['unit_located']):
            decision = 'STOP_INCOMPLETE'
            reason = 'Stop at the declared call/work/session boundary; keep the unresolved claim explicit.'
        assessment(label + '-assessment.json', context, decision, reason, obs['evidence'], index, spent, obs)
        row = {'call': index, 'operation': request['operation'], 'additional_limit': request['budget']['additional_bytes'],
               'new_bytes': report['costs']['new_excerpt_bytes'], 'cycle_new_bytes': spent,
               'total_bytes_including_history': report['costs']['total_excerpt_bytes'],
               'execution_state': report['execution_state'], 'stop_reason': report['stop_reason'],
               'target_results': report['target_results'], 'literal_observation': obs, 'decision': decision,
               'costs': report['costs'], 'context_id': context['id'], 'prefix_audited': True}
        rows.append(row)
        current = report
        print(json.dumps({k: row[k] for k in ('call', 'operation', 'additional_limit', 'new_bytes', 'cycle_new_bytes', 'execution_state', 'decision')}), flush=True)
        return sufficient, obs, decision
    first = copy.deepcopy(prior_request)
    first.update(operation='extend', previous=current['context'], seed=None, targets=[plan['first_target']])
    first['budget'] = {'additional_bytes': 2048, 'new_excerpts': 4, 'parse_bytes': 65536, 'ast_nodes': 10000}
    first['intent'].update(focus_question='Which normalization conditions enable alternative review?',
                           gap='The delivered collector calls normalizeInsightExploration, but its definition has not been delivered.',
                           completion_condition='Deliver the normalization condition and assignment, or report an unresolved or oversized unit explicitly.')
    sufficient, obs, decision = invoke(first)
    if not sufficient and decision != 'STOP_INCOMPLETE':
        session_remaining = current['context']['header']['session_limits']['total_bytes'] - current['costs']['total_excerpt_bytes']
        remaining = min(4096 - spent, session_remaining)
        if remaining > 0 and obs['scope_id'] and len(current['context']['rounds']) < current['context']['header']['session_limits']['rounds']:
            second = copy.deepcopy(first)
            second.update(operation='read', previous=current['context'], targets=[{'kind': 'scope', 'scope_id': obs['scope_id']}])
            second['budget']['additional_bytes'] = remaining
            second['intent'].update(focus_question='Read only the missing normalized scope already located.',
                                    gap='The first call located the definition but did not provide the condition.',
                                    completion_condition='Use the remaining cycle budget to deliver the missing whole interval; stop after this final call whether sufficient or not.')
            sufficient, obs, decision = invoke(second)
        else:
            decision = 'STOP_INCOMPLETE'
    assert len(rows) <= 2 and spent <= 4096
    assert all(sha(Path(x['path']).read_bytes()) == x['sha256'] for x in frozen)
    save('measurement.json', {'kind': 'guided-review-normalizer-cycle', 'calls_used': len(rows), 'additional_bytes_used': spent,
                              'additional_bytes_remaining': 4096 - spent, 'initial_payload_bytes': 4283,
                              'initial_context_id': base_context['id'], 'final_context_id': current['context']['id'],
                              'final_decision': decision, 'normalizer_gap_sufficient': sufficient, 'results': rows,
                              'historical_rounds_and_excerpts_preserved': True, 'source_pool_and_session_limits_unchanged': True,
                              'exante_fingerprints_unchanged': True, 'native_semantic_state': current['semantic_state'],
                              'native_effect_state': current['effect_state'], 'product_modified': False,
                              'remaining_broad_scope_coverage': current['scope_coverage'],
                              'limitations': 'Known guided case; same agent curates and judges. No implemented autonomous review engine, exhaustive caller inventory or dynamic effectiveness measurement.'})


if __name__ == '__main__':
    main()
