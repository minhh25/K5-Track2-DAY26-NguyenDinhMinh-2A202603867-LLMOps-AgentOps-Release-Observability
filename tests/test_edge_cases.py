import copy
import json

import pytest

from lab.bundle import PINNED_FIELDS, compute_digest
from lab.drift import psi
from lab.gate import REQUIRED_METRICS, decide
from lab.release import AUDIT_FIELDS, decide_and_record
from test_public import BUNDLE, FakeBundle, FakeRegistry


def test_digest_nested_order_and_missing_versus_null():
    other = copy.deepcopy(BUNDLE)
    other['params'] = dict(reversed(list(other['params'].items())))
    assert compute_digest(other) == compute_digest(BUNDLE)
    assert compute_digest({}) != compute_digest({'tools': None})


@pytest.mark.parametrize('field', PINNED_FIELDS)
def test_each_pinned_field_changes_digest(field):
    changed = copy.deepcopy(BUNDLE)
    changed[field] = None
    assert compute_digest(changed) != compute_digest(BUNDLE)


@pytest.mark.parametrize('side', ['baseline', 'candidate'])
@pytest.mark.parametrize('key', REQUIRED_METRICS)
@pytest.mark.parametrize('missing', [True, False])
def test_missing_evidence_precedes_known_failure(policy, metrics, side, key, missing):
    reports = {'baseline': metrics(), 'candidate': metrics(tool_error_rate=0.9)}
    if missing:
        reports[side].pop(key)
    else:
        reports[side][key] = None
    gate = decide(**reports, policy=policy)
    assert gate['decision'] == 'INCONCLUSIVE'
    assert any(side in reason and key in reason for reason in gate['reasons'])


@pytest.mark.parametrize('key', ['p95_latency_ms', 'cost_per_item_usd'])
@pytest.mark.parametrize('value', [0, -1])
def test_invalid_ratio_denominator_is_inconclusive(policy, metrics, key, value):
    assert decide(metrics(**{key: value}), metrics(), policy)['decision'] == 'INCONCLUSIVE'


def test_relative_drop_detects_regression_with_valid_output(policy, metrics):
    result = decide(metrics(score=0.95), metrics(score=0.92), policy)
    assert result['decision'] == 'FAIL'
    assert len(result['checks']) == 5
    assert [c['name'] for c in result['checks'] if not c['ok']] == ['score_drop']


def test_all_thresholds_include_equality(policy, metrics):
    base = metrics(n=15, judge_coverage=0.9, score=0.9,
                   p95_latency_ms=1000, cost_per_item_usd=0.001)
    candidate = metrics(n=15, judge_coverage=0.9, score=0.88,
                        json_valid_rate=0.95, tool_error_rate=0.05,
                        p95_latency_ms=1300, cost_per_item_usd=0.002)
    assert decide(base, candidate, policy)['decision'] == 'PASS'


@pytest.mark.parametrize('decision,override,action,version', [
    ('INCONCLUSIVE', None, 'paused', 1),
    ('FAIL', {'name':'emergency-promotion-v1','reason':'Khẩn cấp','ticket':'INC-26'}, 'override-promoted', 2),
    ('INCONCLUSIVE', {'name':'emergency-promotion-v1','reason':'Khẩn cấp','ticket':'INC-26'}, 'override-promoted', 2),
])
def test_release_audit_and_production(tmp_path, policy, decision, override, action, version):
    registry = FakeRegistry()
    path = tmp_path / 'audit.jsonl'
    record = decide_and_record(release_id='rel-edge', gate_result={'decision':decision},
        candidate=FakeBundle(), baseline_entry=registry.by_label(), registry=registry,
        audit_path=path, policy=policy, dataset_version='ds-test', evidence={'gate':'g.json'},
        actor='tester', override=override)
    assert set(record) == set(AUDIT_FIELDS)
    assert record['production_version_after'] == version
    assert record['action'] == action
    assert record['override'] == override
    assert json.loads(path.read_text()) == record


@pytest.mark.parametrize('override', [
    {}, {'name':'unknown','reason':'Gấp','ticket':'INC-26'},
    {'name':'emergency-promotion-v1','reason':'  ','ticket':'INC-26'},
    {'name':'emergency-promotion-v1','reason':'Gấp','ticket':26},
])
def test_invalid_override_never_promotes_or_writes_audit(tmp_path, policy, override):
    registry = FakeRegistry()
    path = tmp_path / 'audit.jsonl'
    with pytest.raises(ValueError):
        decide_and_record(release_id='rel-bad', gate_result={'decision':'FAIL'},
            candidate=FakeBundle(), baseline_entry=registry.by_label(), registry=registry,
            audit_path=path, policy=policy, dataset_version='ds-test', evidence={},
            actor='tester', override=override)
    assert registry.by_label()['version'] == 1
    assert len(registry.versions) == 2
    assert not path.exists()


def test_psi_zero_missing_category_and_symmetry():
    expected, actual = {'a':0.6, 'b':0.4}, {'a':0.2, 'c':0.8}
    assert psi(expected, expected) == 0
    assert psi(expected, actual) > 0.2
    assert psi(expected, actual) == pytest.approx(psi(actual, expected))
    assert psi({}, {}) == 0
