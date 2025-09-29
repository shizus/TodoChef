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
        """Test detecting user ID via API."""
        client = MockTodoistClient()
        service = TodoistService(client)
        
        # Mock config manager without cached user ID
        config_manager = Mock()
        config_manager.config.user_id = None
        
        user_id = service.get_current_user_id(config_manager)
        
        assert user_id == 'test_user_123'
        # Should have created and deleted temp task
        assert len(client.added_tasks) == 1
        assert len(client.deleted_tasks) == 1
        # Should have updated config
        config_manager.update_user_id.assert_called_once_with('test_user_123')
    
    def test_get_todays_and_overdue_tasks(self):
        """Test filtering tasks by due date and assignment."""
        client = MockTodoistClient()
        today = date.today()
        yesterday = date(today.year, today.month, today.day - 1)
        tomorrow = date(today.year, today.month, today.day + 1)
        
        client.tasks = [
            {
                'id': 'task1',
                'content': 'Due today',
                'due': {'date': today.strftime('%Y-%m-%d')},
                'assignee_id': None,
                'project_id': 'proj1'
            },
            {
                'id': 'task2', 
                'content': 'Overdue',
                'due': {'date': yesterday.strftime('%Y-%m-%d')},
                'assignee_id': 'test_user_123',
                'project_id': 'proj1'
            },
            {
                'id': 'task3',
                'content': 'Future task',
                'due': {'date': tomorrow.strftime('%Y-%m-%d')},
                'assignee_id': None,
                'project_id': 'proj1'
            },
            {
                'id': 'task4',
                'content': 'Assigned to someone else',
                'due': {'date': today.strftime('%Y-%m-%d')},
                'assignee_id': 'other_user',
                'project_id': 'proj1'
            }
        ]
        
        client.projects = [{'id': 'proj1', 'name': 'Test Project'}]
        
        service = TodoistService(client)
        
        # Mock config manager
        config_manager = Mock()
        config_manager.sort_tasks_by_config = Mock(side_effect=lambda x: x)
        
        tasks = service.get_todays_and_overdue_tasks(config_manager, 'test_user_123')
        
        # Should return only task1 (unassigned, due today) and task2 (assigned to user, overdue)
        assert len(tasks) == 2
        task_ids = [task['id'] for task in tasks]
        assert 'task1' in task_ids
        assert 'task2' in task_ids
        assert 'task3' not in task_ids  # Future task
        assert 'task4' not in task_ids  # Assigned to someone else
        
        # Should have project names added
        for task in tasks:
            assert task['project_name'] == 'Test Project'
            assert task['duration'] == 15  # Default duration


class TestTodoistAPIClient:
    """Test TodoistAPIClient class."""
    
    def test_init_without_token(self, monkeypatch):
        """Test initialization without API token."""
        monkeypatch.delenv("TODOIST_API_TOKEN", raising=False)
        
        with pytest.raises(TodoistAPIError, match="Todoist API token not found"):
            TodoistAPIClient()
    
    def test_init_with_token(self, monkeypatch):
        """Test initialization with API token."""
        monkeypatch.setenv("TODOIST_API_TOKEN", "test_token")
        
        client = TodoistAPIClient()
        
        assert client.api_token == "test_token"
        assert "Bearer test_token" in client.headers["Authorization"]