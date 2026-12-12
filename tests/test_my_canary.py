from lab.canary import StickyRouter


def test_ramp_keeps_open_sessions_and_only_routes_new_sessions():
    router = StickyRouter()
    sessions = [f'ticket-{i}' for i in range(200)]
    router.set_percent(5)
    initial = {sid: router.assign(sid) for sid in sessions}
    assert set(initial.values()) == {'stable', 'canary'}
    for percent in (25, 50, 100):
        router.set_percent(percent)
        assert {sid: router.assign(sid) for sid in sessions} == initial
    assert router.assign('new-ticket') == 'canary'


def test_abort_drains_canary_without_changing_open_sessions():
    router = StickyRouter()
    router.set_percent(0)
    assert router.assign('stable-ticket') == 'stable'
    router.set_percent(100)
    for sid in ('canary-z', 'canary-a'):
        assert router.assign(sid) == 'canary'
    assert router.abort() == ['canary-a', 'canary-z']
    assert router.canary_percent == 0
    assert router.assign('canary-a') == 'canary'
    router.set_percent(100)
    assert router.assign('new-after-abort') == 'stable'
    router.end_session('canary-a')
    assert router.assign('canary-a') == 'stable'
    assert router.abort() == ['canary-z']
