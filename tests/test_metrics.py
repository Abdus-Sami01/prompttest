import pytest
from prompttest.types import Assertion, AssertionType
from prompttest.metrics import CallMetrics, MetricsCollector, check_latency, check_cost


class TestCallMetrics:
    def test_defaults(self):
        m = CallMetrics()
        assert m.prompt_tokens == 0
        assert m.cost_usd == 0.0

    def test_populated(self):
        m = CallMetrics(
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            cost_usd=0.003,
            model="gpt-4",
            latency_ms=500.0,
        )
        assert m.total_tokens == 150
        assert m.cost_usd == 0.003


class TestMetricsCollector:
    def test_empty_collector(self):
        c = MetricsCollector()
        assert c.total_tokens == 0
        assert c.total_cost == 0.0
        assert c.avg_latency == 0.0

    def test_record_and_aggregate(self):
        c = MetricsCollector()
        c.record(CallMetrics(total_tokens=100, cost_usd=0.01, latency_ms=200))
        c.record(CallMetrics(total_tokens=200, cost_usd=0.02, latency_ms=400))
        assert c.total_tokens == 300
        assert c.total_cost == pytest.approx(0.03)
        assert c.avg_latency == pytest.approx(300.0)

    def test_summary(self):
        c = MetricsCollector()
        c.record(CallMetrics(total_tokens=50, cost_usd=0.005, latency_ms=100))
        s = c.summary()
        assert s["calls"] == 1
        assert s["total_tokens"] == 50
        assert s["total_cost_usd"] == 0.005


class TestLatencyAssertion:
    def test_under_limit(self):
        a = Assertion(type=AssertionType.LATENCY_MAX, value=500)
        r = check_latency(a, 200.0)
        assert r.passed is True

    def test_over_limit(self):
        a = Assertion(type=AssertionType.LATENCY_MAX, value=100)
        r = check_latency(a, 250.0)
        assert r.passed is False
        assert "250.0ms" in r.message


class TestCostAssertion:
    def test_under_limit(self):
        a = Assertion(type=AssertionType.COST_MAX, value=0.01)
        r = check_cost(a, 0.005)
        assert r.passed is True

    def test_over_limit(self):
        a = Assertion(type=AssertionType.COST_MAX, value=0.001)
        r = check_cost(a, 0.005)
        assert r.passed is False
