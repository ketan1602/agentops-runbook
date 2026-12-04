from slos.standard import StandardMonitor, p99
from tests.builders import healthy, make_record


def _names(rows) -> set[str]:
    return {b.name for b in StandardMonitor().violations(rows)}


def test_clean_stream_is_green():
    assert _names(healthy()) == set()


def test_error_rate_fires_on_escaped_exceptions_only():
    assert "error_rate" in _names(healthy()[:19] + [make_record(escaped=True, success=False)])


def test_p99_latency_fires_over_2000_ms():
    assert "p99_latency_ms" in _names(healthy()[:19] + [make_record(latency_ms=2500)])


def test_p99_latency_does_not_fire_under_2000_ms():
    assert "p99_latency_ms" not in _names([make_record(latency_ms=1900) for _ in range(20)])


def test_p99_is_nearest_rank():
    assert p99(list(range(1, 101))) == 99
    assert p99([]) == 0.0
