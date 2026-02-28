import json

import fakeredis
import pytest

from app import scheduler


def test_push_and_pop_task(monkeypatch):
    fake_redis = fakeredis.FakeStrictRedis(decode_responses=True)
    monkeypatch.setattr(scheduler, "redis", type("R", (), {"StrictRedis": lambda *args, **kwargs: fake_redis}))

    sched = scheduler.DistributedScheduler(host="unused", port=0)
    sched.push_task("http://example.com", priority=10)

    got = sched.pop_task()
    assert got == {"url": "http://example.com", "retries": 0}


def test_pop_task_empty_returns_none(monkeypatch):
    fake_redis = fakeredis.FakeStrictRedis(decode_responses=True)
    monkeypatch.setattr(scheduler, "redis", type("R", (), {"StrictRedis": lambda *args, **kwargs: fake_redis}))

    sched = scheduler.DistributedScheduler(host="unused", port=0)
    assert sched.pop_task() is None


def test_pop_task_invalid_json_is_handled(monkeypatch):
    fake_redis = fakeredis.FakeStrictRedis(decode_responses=True)
    monkeypatch.setattr(scheduler, "redis", type("R", (), {"StrictRedis": lambda *args, **kwargs: fake_redis}))

    # Push a malformed payload
    fake_redis.lpush("crawler_tasks", "not-json")

    sched = scheduler.DistributedScheduler(host="unused", port=0)
    assert sched.pop_task() is None
