"""Test Todoist service functionality."""

import pytest
from unittest.mock import Mock, MagicMock
from datetime import date
from src.core.todoist_service import TodoistService, TodoistAPIClient, TodoistAPIError
from src.core.config import ConfigManager


class MockTodoistClient:
    """Mock Todoist client for testing."""
    
    def __init__(self):
        self.tasks = []
        self.projects = []
        self.added_tasks = []
        self.deleted_tasks = []
    
    def get_all_tasks(self):
        return self.tasks
    
    def get_filtered_tasks(self, filter_string):
        """Mock filtered tasks - for testing, return filtered tasks based on simple logic."""
        if filter_string == 'added by: me':
            # Return tasks with creator_id = test_user_123
            return [task for task in self.tasks if task.get('creator_id') == 'test_user_123']
        elif 'today' in filter_string or 'overdue' in filter_string:
            # For testing, return all tasks that have due dates
            from datetime import timedelta
            today = date.today()
            yesterday = today - timedelta(days=1)
            filtered = []
            for task in self.tasks:
                if task.get('due'):
                    due_date_str = task['due'].get('date')
                    if due_date_str:
                        try:
                            due_date = date.fromisoformat(due_date_str)
                            if due_date <= today:  # today or overdue
                                filtered.append(task)
                        except ValueError:
                            continue
            return filtered
        return self.tasks
    
    def get_projects(self):
        return self.projects
    
    def add_task(self, content, project_id=None):
        task = {
            'id': f"task_{len(self.added_tasks) + 1}",
            'content': content,
            'creator_id': 'test_user_123'
        }
        self.added_tasks.append(task)
        return task
    
    def delete_task(self, task_id):
        self.deleted_tasks.append(task_id)
        return True
    
    def complete_task(self, task_id):
        """Mock complete task - for testing purposes."""
        # Find the task and mark it as completed
        for task in self.tasks:
            if task.get('id') == task_id:
                task['is_completed'] = True
                return True
        return False


class TestTodoistService:
    """Test TodoistService class."""
    
    def test_get_project_name(self):
        """Test getting project name by ID."""
        client = MockTodoistClient()
        client.projects = [
            {'id': 'proj1', 'name': 'Work'},
            {'id': 'proj2', 'name': 'Personal'}
        ]
        
        service = TodoistService(client)
        
        assert service.get_project_name('proj1') == 'Work'
        assert service.get_project_name('proj2') == 'Personal'
        assert service.get_project_name('unknown') == 'Unknown'
    
    def test_get_current_user_id_from_cache(self):
        """Test getting user ID from config cache."""
        client = MockTodoistClient()
        service = TodoistService(client)
        
        # Mock config manager with cached user ID
        config_manager = Mock()
        config_manager.config.user_id = 'cached_user_456'
        
        user_id = service.get_current_user_id(config_manager)
        
        assert user_id == 'cached_user_456'
        # Should not have called API
        assert len(client.added_tasks) == 0
    
    def test_get_current_user_id_from_api(self):
        """Test detecting user ID via API using filtered tasks."""
        client = MockTodoistClient()
        # Add a task that would be returned by 'added by: me' filter
        client.tasks = [
            {
                'id': 'task1',
                'content': 'Test task',
                'creator_id': 'test_user_123'
            }
        ]
        
        service = TodoistService(client)
        
        # Mock config manager without cached user ID
        config_manager = Mock()
        config_manager.config.user_id = None
        
        user_id = service.get_current_user_id(config_manager)
        
        assert user_id == 'test_user_123'
        # Should NOT have created/deleted temp tasks (new method)
        assert len(client.added_tasks) == 0
        assert len(client.deleted_tasks) == 0
        # Should have updated config
        config_manager.update_user_id.assert_called_once_with('test_user_123')
    
    def test_get_todays_and_overdue_tasks(self):
        """Test filtering tasks using native Todoist filters."""
        from datetime import timedelta
        client = MockTodoistClient()
        today = date.today()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        
        # Since we're using native Todoist filtering, the mock should only return 
        # tasks that Todoist would return (already filtered by assignment)
        client.tasks = [
            {
                'id': 'task1',
                'content': 'Due today',
                'due': {'date': today.strftime('%Y-%m-%d')},
                'assignee_id': None,  # Unassigned (should be included)
                'project_id': 'proj1'
            },
            {
                'id': 'task2',
                'content': 'Overdue',
                'due': {'date': yesterday.strftime('%Y-%m-%d')},
                'assignee_id': 'test_user_123',  # Assigned to me (should be included)
                'project_id': 'proj1'
            },
            {
                'id': 'task3',
                'content': 'Future task',
                'due': {'date': tomorrow.strftime('%Y-%m-%d')},
                'assignee_id': None,  # Future task (should be excluded by date filter)
                'project_id': 'proj1'
            }
            # Note: Not including task assigned to someone else as Todoist filter would exclude it
        ]
        
        client.projects = [{'id': 'proj1', 'name': 'Test Project'}]
        
        service = TodoistService(client)
        
        # Mock config manager
        config_manager = Mock()
        config_manager.sort_tasks_by_config = Mock(side_effect=lambda x: x)
        
        tasks = service.get_todays_and_overdue_tasks(config_manager, 'test_user_123')
        
        # Should return task1 (due today) and task2 (overdue), but not task3 (future)
        assert len(tasks) == 2
        task_ids = [task['id'] for task in tasks]
        assert 'task1' in task_ids
        assert 'task2' in task_ids
        assert 'task3' not in task_ids  # Future task filtered out
        
        # Should have project names and duration added
        for task in tasks:
            assert task['project_name'] == 'Test Project'
            assert task['duration'] == 15  # Default duration
            assert 'due_date' in task  # Should have due_date field
class TestTodoistAPIClient:
    """Test TodoistAPIClient class."""
    
    def test_init_without_token(self, monkeypatch):
        """Test initialization without API token."""
        # Mock both environment variable and load_dotenv
        monkeypatch.delenv("TODOIST_API_TOKEN", raising=False)
        monkeypatch.setattr("src.core.todoist_service.load_dotenv", lambda: None)
        
        with pytest.raises(TodoistAPIError, match="Todoist API token not found"):
            TodoistAPIClient()
    
    def test_init_with_token(self, monkeypatch):
        """Test initialization with API token."""
        monkeypatch.setenv("TODOIST_API_TOKEN", "test_token")
        
        client = TodoistAPIClient()
        
        assert client.api_token == "test_token"
        assert "Bearer test_token" in client.headers["Authorization"]