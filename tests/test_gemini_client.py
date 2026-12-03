import pytest

from app.gemini_client import with_retry


class Transient(Exception):
    pass


class Permanent(Exception):
    pass


def is_transient(exc):
    return isinstance(exc, Transient)


def test_returns_on_first_success():
    assert with_retry(lambda: "ok", should_retry=is_transient, sleep=lambda s: None) == "ok"


def test_retries_transient_then_succeeds():
    calls = []
    sleeps = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise Transient()
        return "ok"

    result = with_retry(flaky, should_retry=is_transient, attempts=3, sleep=sleeps.append)
    assert result == "ok"
    assert len(calls) == 3
    assert len(sleeps) == 2


def test_gives_up_after_attempts():
    def always_fails():
        raise Transient()

    with pytest.raises(Transient):
        with_retry(always_fails, should_retry=is_transient, attempts=3, sleep=lambda s: None)


def test_permanent_error_is_not_retried():
    calls = []

    def bad():
        calls.append(1)
        raise Permanent()

    with pytest.raises(Permanent):
        with_retry(bad, should_retry=is_transient, sleep=lambda s: None)
    assert len(calls) == 1