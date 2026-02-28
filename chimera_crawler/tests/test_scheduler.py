import fakeredis

from app.scheduler import DistributedScheduler


def test_scheduler_push_and_pop_with_fake_redis(monkeypatch):
    fake_redis = fakeredis.FakeStrictRedis(decode_responses=True)

    # Patch the redis client used by the scheduler so tests don't require a running Redis server.
    monkeypatch.setattr("app.scheduler.redis.StrictRedis", lambda host, port, decode_responses: fake_redis)

    scheduler = DistributedScheduler(host="localhost", port=6379)

    scheduler.push_task("http://example.com", priority=5)
    task = scheduler.pop_task()

    assert task["url"] == "http://example.com"
    assert task["retries"] == 0

    # When the queue is empty, pop_task should return None
    assert scheduler.pop_task() is None
