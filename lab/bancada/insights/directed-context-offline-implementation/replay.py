"""Exercise the built offline CLI on immutable Bateia sources; no network or model."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent

def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

def main():
    binary = sys.argv[1] if len(sys.argv) > 1 else '/tmp/bateia-directed-offline'
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    paths = ['01_core/usecase/insight_collection.go', '01_core/usecase/insight_exploration.go']
    files = []
    for path in paths:
        raw = subprocess.check_output(['git', 'show', head + ':' + path], cwd=ROOT)
        files.append({'path': path, 'content': raw.decode(), 'content_sha256': hashlib.sha256(raw).hexdigest()})
    owner, repo = 'Antigravity', 'Bateia'
    remote = subprocess.run(['git', 'remote', 'get-url', 'origin'], cwd=ROOT, capture_output=True, text=True)
    if remote.returncode == 0:
        url = remote.stdout.strip()
        path = urlsplit(url).path if '://' in url else url.split(':', 1)[-1]
        parts = path.removesuffix('.git').strip('/').split('/')
        if len(parts) >= 2:
            owner, repo = parts[-2:]
    request = {
        'schema_version': 'insight-directed-request-v1', 'policy_id': 'offline-go-whole-gaps-v1',
        'operation': 'start', 'intent': {
            'question': 'When is alternative review forced, and what does it change?',
            'focus_question': 'Read the assignment and the consuming branch.',
            'gap': 'The forcing caller and the review branch have not both been inspected.',
            'completion_condition': 'Deliver both controlling regions or explicitly list the missing region.'},
        'source': {'repository': {'owner': owner, 'repo': repo, 'commit': head}, 'files': files},
        'seed': None, 'previous': None,
        'session_limits': {'total_bytes': 32768, 'total_excerpts': 64, 'total_scopes': 16, 'rounds': 8},
        'targets': [{'kind': 'symbol', 'path': paths[0], 'name': 'CollectInsightEvidence', 'receiver': None},
                    {'kind': 'symbol', 'path': paths[1], 'name': 'ExploreInsights', 'receiver': None}],
        'budget': {'additional_bytes': 8192, 'new_excerpts': 8, 'parse_bytes': 1048576, 'ast_nodes': 50000}}
    schema = json.loads((HERE.parent / 'directed-context-offline-spec/schema.json').read_text())
    validator = Draft202012Validator(schema)
    def invoke(label, value):
        validator.validate(value)
        save(label + '-request.json', value)
        run = subprocess.run([binary, 'idea', 'insights', 'deepen', '--input', str(HERE / (label + '-request.json'))],
                             cwd=ROOT, capture_output=True, timeout=30)
        if run.returncode:
            raise RuntimeError(run.stderr.decode())
        report = json.loads(run.stdout)
        validator.validate(report)
        (HERE / (label + '-report.json')).write_bytes(run.stdout)
        return report
    first = invoke('01-start', request)
    # These exact bounds are discovered from the frozen source for this replay only.
    lines = files[1]['content'].splitlines()
    start = next(i + 1 for i, line in enumerate(lines) if line.strip() == 'if request.ReviewAlternatives {')
    end = next(i for i in range(start, len(lines)) if lines[i].strip() == 'if request.AlgorithmIdeas {')
    request['operation'] = 'read'
    request['previous'] = first['context']
    request['targets'] = [{'kind': 'range', 'path': paths[1], 'start_line': start, 'end_line': end}]
    request['budget']['additional_bytes'] = 2048
    request['intent']['focus_question'] = 'Read only the missing ReviewAlternatives branch.'
    request['intent']['gap'] = 'The initial whole-function request may exceed the per-round payload budget.'
    second = invoke('02-read', request)
    assert second['context']['rounds'][:-1] == first['context']['rounds']
    excerpts = [x for round_ in second['context']['rounds'] for x in round_['excerpts_added']]
    assignment = any('request.ReviewAlternatives = true' in x['text'] for x in excerpts)
    branch = any('if request.ReviewAlternatives {' in x['text'] and 'COVERAGE_REVIEW' in x['text'] for x in excerpts)
    assert assignment and branch
    assert second['semantic_state'] == 'NOT_ASSESSED' and second['effect_state'] == 'UNVERIFIED'
    save('replay-summary.json', {
        'commit': head, 'source_origin': 'git show immutable commit, not dirty workspace',
        'initial_state': first['execution_state'], 'initial_new_bytes': first['costs']['new_excerpt_bytes'],
        'continuation_state': second['execution_state'], 'additional_limit': 2048,
        'additional_bytes': second['costs']['new_excerpt_bytes'],
        'prior_rounds_preserved': True, 'assignment_delivered': assignment, 'branch_delivered': branch,
        'coverage': second['scope_coverage'],
        'research_assessment': 'Enough literal context for the narrow assignment-and-branch question; not proof of runtime behavior or broader review quality.',
        'network_or_model_calls': 0})
    print(json.dumps({'start': first['execution_state'], 'read': second['execution_state'],
                      'additional_bytes': second['costs']['new_excerpt_bytes'], 'preserved': True}))

if __name__ == '__main__':
    main()
