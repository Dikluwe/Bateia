"""Verify old files and reverse only the seven authorized integration edits in memory."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent


def original_bytes(path, data):
    text = data.decode()
    if path == '00_nucleo/arquitetura/README.md':
        return ''.join(line for line in text.splitlines(keepends=True)
                       if not line.startswith('| Aprofundamento dirigido offline |')).encode()
    if path == '00_nucleo/contratos/README.md':
        return text.split('\nA primeira fatia offline é materializada pelo [passo0170]', 1)[0].encode()
    if path == '00_nucleo/passos/README.md':
        return text.split('\n- [0170 — Materializar aprofundamento dirigido offline]', 1)[0].encode()
    if path in ('00_nucleo/prompts/02_shell/cli/idea_insights.md', '00_nucleo/prompts/02_shell/cli/idea_insights_test.md'):
        return text.split('\n\n## 0170 — Aprofundamento dirigido offline\n\n', 1)[0].encode()
    if path == '02_shell/cli/idea_insights.go':
        text = text.replace('@updated 2026-11-16', '@updated 2026-10-28', 1)
        return text.replace('\tif len(args) > 0 && args[0] == "deepen" {\n\t\treturn runInsightDirectedContext(args[1:], stdout)\n\t}\n', '', 1).encode()
    if path == '02_shell/cli/idea_insights_test.go':
        text = text.replace('@updated 2026-11-16', '@updated 2026-10-06', 1)
        return text.split('\nfunc TestInsightDeepenDispatchRequiresInput', 1)[0].encode()
    return None


def main():
    baseline = json.loads((HERE / 'before.json').read_text())
    changed, unexpected, missing = [], [], []
    for item in baseline['files']:
        path = item['path']
        file = ROOT / path
        if not file.is_file():
            missing.append(path)
            continue
        data = file.read_bytes()
        if hashlib.sha256(data).hexdigest() == item['sha256']:
            continue
        restored = original_bytes(path, data)
        if restored is None or hashlib.sha256(restored).hexdigest() != item['sha256']:
            unexpected.append(path)
        changed.append(path)
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    assert head == baseline['head'] and not unexpected and not missing, (head, unexpected, missing)
    result = {'preexisting_files': len(baseline['files']), 'head_unchanged': head,
              'authorized_modified_files': changed, 'authorized_edits_reversed_in_memory_and_hash_verified': True,
              'unexpected_changes': unexpected, 'missing_files': missing,
              'historical_records_and_preexisting_local_changes_preserved': True}
    (HERE / 'preservation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'preexisting_files': len(baseline['files']), 'authorized_edits': len(changed),
                      'all_original_bytes_verified': True}))


if __name__ == '__main__':
    main()
