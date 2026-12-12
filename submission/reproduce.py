"""Tái hiện bài thực hành trong thư mục mới, giữ nguyên kết quả đã nộp."""
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    work = Path(tempfile.mkdtemp(prefix='day26-replay-'))
    for folder in ('src', 'data', 'tests'):
        shutil.copytree(ROOT / folder, work / folder, ignore=shutil.ignore_patterns('__pycache__'))
    for filename in ('student.yaml', 'release/policy.yaml', 'release/bundles/v1.yaml',
                     'release/bundles/v2.yaml', 'scratch/v1-temp.yaml'):
        target = work / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / filename, target)
    evidence = work / 'submission/evidence'
    evidence.mkdir(parents=True)

    def run(name, *args, expected=0):
        command = [sys.executable, 'src/run.py', *args]
        result = subprocess.run(command, cwd=work, capture_output=True, text=True)
        (evidence / f'{name}.txt').write_text(
            '$ ' + shlex.join(command) + '\n' + result.stdout + result.stderr
            + f'\nExit code: {result.returncode}\n')
        print(f'{name}: exit {result.returncode}')
        if result.returncode != expected:
            raise RuntimeError(result.stdout + result.stderr)

    run('init', 'init', '--no-trace')
    run('baseline', 'eval', '--label', 'production', '--no-trace', '--out', 'submission/reports/baseline-v1.json')
    run('small', 'eval', '--bundle', 'release/bundles/v1.yaml', '--limit', '10', '--no-trace', '--out', 'submission/reports/v1-small.json')
    run('gate-small', 'gate', '--baseline', 'submission/reports/baseline-v1.json', '--candidate', 'submission/reports/v1-small.json', expected=2)
    run('temperature', 'eval', '--bundle', 'scratch/v1-temp.yaml', '--no-trace', '--out', 'submission/reports/v1-temperature.json')
    run('gate-temp', 'gate', '--baseline', 'submission/reports/baseline-v1.json', '--candidate', 'submission/reports/v1-temperature.json', expected=1)
    run('ci-v2', 'ci', '--candidate', 'release/bundles/v2.yaml')
    run('paused', 'release', '--candidate', 'release/bundles/v2.yaml', '--judge-timeout', '0.3', '--no-trace')
    run('promoted', 'release', '--candidate', 'release/bundles/v2.yaml', '--no-trace')
    run('fault', 'make-fault')
    run('diff', 'diff', '--a', 'release/bundles/v2.yaml', '--b', 'release/bundles/v3-hotfix.yaml')
    run('ci-hotfix', 'ci', '--candidate', 'release/bundles/v3-hotfix.yaml', expected=1)
    run('blocked', 'release', '--candidate', 'release/bundles/v3-hotfix.yaml', '--no-trace')
    run('override', 'release', '--candidate', 'release/bundles/v3-hotfix.yaml', '--no-trace',
        '--override', 'emergency-promotion-v1', '--reason', 'Diễn tập hotfix cục bộ', '--ticket', 'INC-D26-001')
    run('observe', 'eval', '--label', 'production', '--no-trace', '--out', 'submission/reports/production-hotfix.json')
    run('rollback', 'rollback', '--to-version', '2', '--reason', 'Khôi phục v2 sau diễn tập', '--ticket', 'INC-D26-001', '--no-trace')
    run('drift', 'drift')
    run('peak', 'eval', '--label', 'production', '--dataset', 'peak', '--no-trace', '--out', 'submission/reports/production-v2-peak.json')
    run('status', 'status')
    original = json.loads((ROOT / 'submission/reports/production-hotfix.json').read_text())
    replay = json.loads((work / 'submission/reports/production-hotfix.json').read_text())
    assert original['metrics'] == replay['metrics']
    print(f'Kết quả tái hiện: {work}')


if __name__ == '__main__':
    main()
