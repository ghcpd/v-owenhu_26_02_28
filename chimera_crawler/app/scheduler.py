import redis
import json

class DistributedScheduler:
    def __init__(self, host='localhost', port=6379):
        self.client = redis.StrictRedis(host=host, port=port, decode_responses=True)
        self.queue_name = "crawler_tasks"

    def push_task(self, url: str, priority: int = 0):
        task = json.dumps({"url": url, "retries": 0})
        self.client.lpush(self.queue_name, task)

    def pop_task(self):
        task_data = self.client.rpop(self.queue_name)
        return json.loads(task_data) if task_data else None
