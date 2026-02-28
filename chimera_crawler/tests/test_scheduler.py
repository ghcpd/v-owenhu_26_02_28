import pytest
import json
from unittest.mock import Mock, MagicMock, patch
from app.scheduler import DistributedScheduler


class TestDistributedSchedulerInit:
    """Test DistributedScheduler initialization."""

    def test_scheduler_init_with_defaults(self):
        """DistributedScheduler should initialize with default host and port."""
        with patch('app.scheduler.redis.StrictRedis') as mock_redis:
            scheduler = DistributedScheduler()
            mock_redis.assert_called_once_with(host='localhost', port=6379, decode_responses=True)
            assert scheduler.queue_name == "crawler_tasks"

    def test_scheduler_init_with_custom_host_port(self):
        """DistributedScheduler should initialize with custom host and port."""
        with patch('app.scheduler.redis.StrictRedis') as mock_redis:
            scheduler = DistributedScheduler(host='redis.custom.com', port=6380)
            mock_redis.assert_called_once_with(host='redis.custom.com', port=6380, decode_responses=True)
            assert scheduler.queue_name == "crawler_tasks"

    def test_scheduler_queue_name(self):
        """DistributedScheduler should have correct queue name."""
        with patch('app.scheduler.redis.StrictRedis'):
            scheduler = DistributedScheduler()
            assert scheduler.queue_name == "crawler_tasks"


class TestDistributedSchedulerPushTask:
    """Test task pushing functionality."""

    def test_push_task_basic(self):
        """push_task should add task to queue with correct format."""
        mock_client = Mock()
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            scheduler.push_task("http://example.com")

            # Verify lpush was called with correct arguments
            mock_client.lpush.assert_called_once()
            call_args = mock_client.lpush.call_args
            assert call_args[0][0] == "crawler_tasks"

            # Verify the task was serialized as JSON
            task_data = call_args[0][1]
            task_dict = json.loads(task_data)
            assert task_dict["url"] == "http://example.com"
            assert task_dict["retries"] == 0

    def test_push_task_with_priority(self):
        """push_task should accept priority parameter (for future use)."""
        mock_client = Mock()
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            scheduler.push_task("http://example.com", priority=5)

            # Verify lpush was called
            mock_client.lpush.assert_called_once()
            call_args = mock_client.lpush.call_args
            task_data = call_args[0][1]
            task_dict = json.loads(task_data)
            assert task_dict["url"] == "http://example.com"

    def test_push_task_multiple_urls(self):
        """push_task should handle multiple different URLs."""
        mock_client = Mock()
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            urls = [
                "http://example1.com",
                "http://example2.com",
                "http://example3.com",
            ]
            
            for url in urls:
                scheduler.push_task(url)

            assert mock_client.lpush.call_count == 3
            
            # Verify each URL was pushed correctly
            for i, call in enumerate(mock_client.lpush.call_args_list):
                task_data = call[0][1]
                task_dict = json.loads(task_data)
                assert task_dict["url"] == urls[i]
                assert task_dict["retries"] == 0

    def test_push_task_with_special_characters_in_url(self):
        """push_task should handle URLs with special characters."""
        mock_client = Mock()
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            url = "http://example.com/path?query=value&other=param#section"
            scheduler.push_task(url)

            call_args = mock_client.lpush.call_args
            task_data = call_args[0][1]
            task_dict = json.loads(task_data)
            assert task_dict["url"] == url

    def test_push_task_with_unicode_url(self):
        """push_task should handle URLs with unicode characters."""
        mock_client = Mock()
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            url = "http://example.com/café/produtos"
            scheduler.push_task(url)

            call_args = mock_client.lpush.call_args
            task_data = call_args[0][1]
            task_dict = json.loads(task_data)
            assert task_dict["url"] == url

    def test_push_task_redis_error(self):
        """push_task should propagate Redis connection errors."""
        mock_client = Mock()
        mock_client.lpush.side_effect = Exception("Redis connection failed")
        
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            with pytest.raises(Exception, match="Redis connection failed"):
                scheduler.push_task("http://example.com")


class TestDistributedSchedulerPopTask:
    """Test task popping functionality."""

    def test_pop_task_success(self):
        """pop_task should return parsed task from queue."""
        mock_client = Mock()
        task_json = json.dumps({"url": "http://example.com", "retries": 0})
        mock_client.rpop.return_value = task_json

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            result = scheduler.pop_task()

            mock_client.rpop.assert_called_once_with("crawler_tasks")
            assert result == {"url": "http://example.com", "retries": 0}

    def test_pop_task_empty_queue(self):
        """pop_task should return None when queue is empty."""
        mock_client = Mock()
        mock_client.rpop.return_value = None

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            result = scheduler.pop_task()

            mock_client.rpop.assert_called_once_with("crawler_tasks")
            assert result is None

    def test_pop_task_multiple(self):
        """pop_task should handle multiple sequential pops."""
        mock_client = Mock()
        tasks = [
            json.dumps({"url": "http://example1.com", "retries": 0}),
            json.dumps({"url": "http://example2.com", "retries": 1}),
            json.dumps({"url": "http://example3.com", "retries": 2}),
        ]
        mock_client.rpop.side_effect = tasks

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            result1 = scheduler.pop_task()
            result2 = scheduler.pop_task()
            result3 = scheduler.pop_task()

            assert result1 == {"url": "http://example1.com", "retries": 0}
            assert result2 == {"url": "http://example2.com", "retries": 1}
            assert result3 == {"url": "http://example3.com", "retries": 2}
            assert mock_client.rpop.call_count == 3

    def test_pop_task_then_empty(self):
        """pop_task should handle transition from full to empty queue."""
        mock_client = Mock()
        task_json = json.dumps({"url": "http://example.com", "retries": 0})
        mock_client.rpop.side_effect = [task_json, None]

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            result1 = scheduler.pop_task()
            result2 = scheduler.pop_task()

            assert result1 == {"url": "http://example.com", "retries": 0}
            assert result2 is None

    def test_pop_task_invalid_json(self):
        """pop_task should raise JSONDecodeError for invalid JSON."""
        mock_client = Mock()
        mock_client.rpop.return_value = "invalid json content"

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            with pytest.raises(Exception):  # JSONDecodeError is a subclass of Exception
                scheduler.pop_task()

    def test_pop_task_redis_error(self):
        """pop_task should propagate Redis errors."""
        mock_client = Mock()
        mock_client.rpop.side_effect = Exception("Redis connection failed")

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            with pytest.raises(Exception, match="Redis connection failed"):
                scheduler.pop_task()

    def test_pop_task_with_extra_fields(self):
        """pop_task should handle tasks with extra fields."""
        mock_client = Mock()
        task_json = json.dumps({
            "url": "http://example.com",
            "retries": 0,
            "priority": 5,
            "timestamp": 1234567890
        })
        mock_client.rpop.return_value = task_json

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            result = scheduler.pop_task()

            assert result["url"] == "http://example.com"
            assert result["retries"] == 0
            assert result["priority"] == 5
            assert result["timestamp"] == 1234567890


class TestDistributedSchedulerIntegration:
    """Integration tests for DistributedScheduler push/pop workflow."""

    def test_push_and_pop_workflow(self):
        """Integration: Push and pop should work together correctly."""
        mock_client = Mock()
        
        # First call: lpush for push_task
        # Second call: rpop for pop_task
        pushed_task = json.dumps({"url": "http://example.com", "retries": 0})
        mock_client.rpop.return_value = pushed_task

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            # Push a task
            scheduler.push_task("http://example.com")
            
            # Pop the task
            result = scheduler.pop_task()

            assert mock_client.lpush.called
            assert mock_client.rpop.called
            assert result["url"] == "http://example.com"

    def test_multiple_push_pop_workflow(self):
        """Integration: Multiple push and pop operations."""
        mock_client = Mock()
        
        tasks = [
            json.dumps({"url": "http://example1.com", "retries": 0}),
            json.dumps({"url": "http://example2.com", "retries": 0}),
            json.dumps({"url": "http://example3.com", "retries": 0}),
            None,  # Empty queue
        ]
        mock_client.rpop.side_effect = tasks

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            # Push multiple tasks
            urls = ["http://example1.com", "http://example2.com", "http://example3.com"]
            for url in urls:
                scheduler.push_task(url)
            
            # Pop all tasks
            results = []
            for _ in range(4):
                result = scheduler.pop_task()
                if result:
                    results.append(result)
                else:
                    break

            assert len(results) == 3
            assert mock_client.lpush.call_count == 3
            assert mock_client.rpop.call_count == 4


class TestDistributedSchedulerEdgeCases:
    """Test edge cases and error conditions."""

    def test_push_task_empty_url(self):
        """push_task should accept empty URL strings."""
        mock_client = Mock()
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            scheduler.push_task("")

            call_args = mock_client.lpush.call_args
            task_data = call_args[0][1]
            task_dict = json.loads(task_data)
            assert task_dict["url"] == ""

    def test_push_task_very_long_url(self):
        """push_task should handle very long URLs."""
        mock_client = Mock()
        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            
            long_url = "http://example.com/" + "a" * 10000
            scheduler.push_task(long_url)

            call_args = mock_client.lpush.call_args
            task_data = call_args[0][1]
            task_dict = json.loads(task_data)
            assert task_dict["url"] == long_url

    def test_pop_task_empty_json_object(self):
        """pop_task should handle empty JSON objects."""
        mock_client = Mock()
        mock_client.rpop.return_value = "{}"

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            result = scheduler.pop_task()

            assert result == {}

    def test_pop_task_json_with_null_values(self):
        """pop_task should handle JSON with null values."""
        mock_client = Mock()
        task_json = json.dumps({"url": None, "retries": None})
        mock_client.rpop.return_value = task_json

        with patch('app.scheduler.redis.StrictRedis', return_value=mock_client):
            scheduler = DistributedScheduler()
            result = scheduler.pop_task()

            assert result["url"] is None
            assert result["retries"] is None
