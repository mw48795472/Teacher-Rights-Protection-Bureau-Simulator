from agents import eta


def test_estimate_default_then_measured():
    eta.reset()
    e = eta.estimate(20)
    assert not e["measured"] and e["calls"] == 29 and e["seconds"] == 29 * eta.DEFAULT_CALL_SEC
    eta.record(22, 0.0, 0)          # 캐시·오프라인 실행은 기록하지 않는다
    assert not eta.estimate(22)["measured"]
    eta.record(20, 100.0, 28)
    e = eta.estimate(10)
    assert e["measured"] and e["runs"] == 1 and e["seconds"] == 50.0 and e["calls"] == 14
    eta.reset()


def test_fmt():
    assert eta.fmt(42.4) == "42초"
    assert eta.fmt(60) == "1분"
    assert eta.fmt(155) == "2분 35초"
