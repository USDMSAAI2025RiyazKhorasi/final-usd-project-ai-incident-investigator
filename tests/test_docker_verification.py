from agent.remediation.environment import DockerEnvironment


class FakeDockerEnvironment(DockerEnvironment):
    def __init__(self, baseline_values, metric_values, alert_firing, verification_s=30):
        self._baseline_values = baseline_values
        self._metric_values = iter(metric_values)
        self._is_alert_firing = alert_firing
        super().__init__(
            alertname="HighErrorRate",
            alert_service="gateway",
            alert_started_at="2026-11-30T00:15:00Z",
            verification_s=verification_s,
        )

    def _query_range(self, query, start, end):
        assert 'service="gateway"' in query
        return self._baseline_values

    def _query_instant(self, query):
        return next(self._metric_values)

    def alert_firing(self):
        return self._is_alert_firing


def test_live_verification_requires_alert_clear_and_stable_metric(monkeypatch):
    import agent.remediation.environment as environment

    clock = {"now": 0.0}
    monkeypatch.setattr(environment.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(environment.time, "sleep", lambda seconds: clock.__setitem__("now", clock["now"] + seconds))

    env = FakeDockerEnvironment([0.01, 0.01, 0.01], [0.01, 0.01, 0.01], alert_firing=False)
    result = env.verify(None)

    assert result["resolved"] is True
    assert result["alert_cleared"] is True
    assert result["metric_in_band"] is True
    assert result["stable_samples"] == 3
    assert env.baseline["lower"] == 0.006
    assert env.baseline["upper"] == 0.014


def test_live_verification_fails_when_metric_does_not_return_to_baseline(monkeypatch):
    import agent.remediation.environment as environment

    clock = {"now": 0.0}
    monkeypatch.setattr(environment.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(environment.time, "sleep", lambda seconds: clock.__setitem__("now", clock["now"] + seconds))

    env = FakeDockerEnvironment([0.01, 0.01, 0.01], [0.2, 0.2, 0.2], alert_firing=False)
    result = env.verify(None)

    assert result["resolved"] is False
    assert result["alert_cleared"] is True
    assert result["metric_in_band"] is False
    assert result["stable_samples"] == 0


def test_live_verification_requires_alert_to_clear(monkeypatch):
    import agent.remediation.environment as environment

    clock = {"now": 0.0}
    monkeypatch.setattr(environment.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(environment.time, "sleep", lambda seconds: clock.__setitem__("now", clock["now"] + seconds))

    env = FakeDockerEnvironment([0.01, 0.01, 0.01], [0.01, 0.01, 0.01], alert_firing=True)
    result = env.verify(None)

    assert result["resolved"] is False
    assert result["alert_cleared"] is False
    assert result["metric_in_band"] is True


def test_live_verification_fails_closed_without_baseline_or_metric(monkeypatch):
    import agent.remediation.environment as environment

    monkeypatch.setattr(environment.time, "monotonic", lambda: 0.0)
    env = FakeDockerEnvironment([], [None], alert_firing=False, verification_s=0)

    result = env.verify(None)

    assert result["resolved"] is False
    assert result["metric_in_band"] is False
    assert "baseline query returned only 0 samples" in result["metric_error"]
