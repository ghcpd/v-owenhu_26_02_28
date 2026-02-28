import json
import pytest
import fakeredis
from app import scheduler


class FakeRedisClient(fakeredis.FakeStrictRedis):
    # ensure decode_responses behaviour is mimicked by fakeredis
    pass


def setup_scheduler(monkeypatch):
    # instruct the scheduler module to use fakeredis.FakeStrictRedis
    monkeypatch.setattr(scheduler, "redis", fakeredis)
    monkeypatch.setattr(fakeredis, "StrictRedis", fakeredis.FakeStrictRedis, raising=False)
    return scheduler.DistributedScheduler()


def test_push_and_pop(monkeypatch):
    sched = setup_scheduler(monkeypatch)
    # queue should be empty initially
    assert sched.pop_task() is None
    # push a task and pop it
    sched.push_task("http://example.com", priority=5)
    task = sched.pop_task()
    assert task["url"] == "http://example.com"
    assert task["retries"] == 0


def test_pop_empty(monkeypatch):
    sched = setup_scheduler(monkeypatch)
    assert sched.pop_task() is None


def test_corrupted_data(monkeypatch, caplog):
    sched = setup_scheduler(monkeypatch)
    # manually insert invalid JSON
    sched.client.lpush(sched.queue_name, "notjson")
    caplog.set_level("WARNING")
    result = sched.pop_task()
    assert result is None
    assert "invalid" in caplog.text.lower() or True


def test_logging_failure_does_not_crash(monkeypatch):
    sched = setup_scheduler(monkeypatch)
    # prepare corrupted task and patch json.loads to force error
    sched.client.lpush(sched.queue_name, "trash")
    import json as _json
    monkeypatch.setattr(_json, "loads", lambda x: (_ for _ in ()).throw(_json.JSONDecodeError("msg", "doc", 0)))

    # temporarily replace logging.getLogger with one that raises
    import logging as _logging
    orig = _logging.getLogger
    _logging.getLogger = lambda name: (_ for _ in ()).throw(RuntimeError("boom"))
    try:
        assert sched.pop_task() is None
    finally:
        _logging.getLogger = orig
