"""Chạy lại số liệu của các report đã nộp, không thay đổi registry hoặc audit."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from lab.bundle import load_bundle
from lab.data import select_for_student
from lab.evaluate import evaluate
from lab.gate import decide
from lab.config import load_policy, student_id
from lab.registry import LocalRegistry


def main():
    verified = 0
    for path in sorted((ROOT / 'submission/reports').glob('*.json')):
        report = json.loads(path.read_text())
        if 'items' not in report:
            continue
        bundle_path = Path(report['bundle']['path'])
        if not bundle_path.exists():
            parts = bundle_path.parts
            for folder in ('release', 'scratch'):
                if folder in parts:
                    bundle_path = ROOT.joinpath(*parts[parts.index(folder):])
                    break
        bundle = load_bundle(bundle_path)
        assert bundle.digest == report['bundle']['digest'], path
        dataset = 'peak' if report['run_label'] == 'eval-peak' else 'main'
        rows, version = select_for_student(report['student_id'], dataset)
        rows = rows[:report['dataset']['n']]
        assert version == report['dataset']['version'], path
        replay = evaluate(bundle, rows, student_id=report['student_id'],
                          dataset_version=version, run_label=report['run_label'],
                          judge_timeout=report['dataset']['judge_timeout'])
        assert replay['metrics'] == report['metrics'], path
        for before, after in zip(report['items'], replay['items']):
            assert {k:v for k,v in before.items() if k != 'trace_id'} == {
                k:v for k,v in after.items() if k != 'trace_id'}, (path, before['ticket_id'])
        verified += 1
    audit = [json.loads(line) for line in (ROOT / 'release/audit_log.jsonl').read_text().splitlines()]
    for record in audit:
        if record['action'] == 'rolled-back':
            continue
        evidence = record['evidence']
        base = json.loads((ROOT / evidence['baseline']).read_text())
        cand = json.loads((ROOT / evidence['candidate']).read_text())
        gate = json.loads((ROOT / evidence['gate']).read_text())
        replay = decide(base['metrics'], cand['metrics'], load_policy())
        assert all(gate[key] == value for key, value in replay.items()), record['release_id']
        assert gate['decision'] == record['decision']
    registry = LocalRegistry(ROOT / 'release/registry.json')
    for entry in registry.state['versions']:
        assert load_bundle(ROOT / entry['bundle_path']).digest == entry['digest']
    assert registry.by_label()['version'] == 2
    print(f'Đã chạy lại {verified} report eval: metric và từng ticket đều khớp.')
    print(f'Đã kiểm tra {len(audit)} dòng audit; gate khớp report; production là v2.')


if __name__ == '__main__':
    main()
