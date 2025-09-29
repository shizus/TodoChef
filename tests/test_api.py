"""Test main API functionality."""

import tempfile
import os
from unittest.mock import Mock, patch
from src.core.api import TodoistPlannerAPI
from src.types import Task


class TestTodoistPlannerAPI:
    """Test TodoistPlannerAPI class."""
    
    def test_initialization(self):
        """Test API initialization."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            
            # Mock the TodoistAPIClient to avoid needing real API token
            with patch('src.core.api.TodoistAPIClient') as mock_client_class:
                mock_client = Mock()
                mock_client_class.return_value = mock_client
                
                api = TodoistPlannerAPI(config_file=config_file)
                
                assert api.config_manager is not None
                assert api.todoist_service is not None
                assert api.planning_service is not None
    
    def test_get_todays_tasks(self):
        """Test getting today's tasks."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            
            # Mock dependencies
            mock_client = Mock()
            mock_storage = Mock()
            
            with patch('src.core.api.TodoistAPIClient', return_value=mock_client):
                with patch('src.core.api.FileTaskStorage', return_value=mock_storage):
                    api = TodoistPlannerAPI(config_file=config_file)
                    
                    # Mock the todoist service response
                    mock_task_data = [
                        {
                            'id': '1',
                            'content': 'Test task',
                            'description': '',
                            'project_id': 'proj1',
                            'project_name': 'Test Project',
                            'due': {'date': '2025-09-29'},
                            'priority': 4,
                            'labels': [],
                            'duration': 15
                        }
                    ]
                    
                    api.todoist_service.get_todays_and_overdue_tasks = Mock(return_value=mock_task_data)
                    
                    tasks = api.get_todays_tasks()
                    
                    assert len(tasks) == 1
                    assert tasks[0].id == '1'
                    assert tasks[0].content == 'Test task'
                    assert tasks[0].duration == 15
    
    def test_load_cached_tasks(self):
        """Test loading cached tasks."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            
            mock_client = Mock()
            mock_storage = Mock()
            
            # Mock storage to return tasks
            mock_tasks = [
                Task(
                    id="1",
                    content="Cached task",
                    description="",
                    project_id="proj1",
                    project_name="Test",
                    due_date="2025-09-29",
                    priority=4,
                    labels=[],
                    duration=20
                )
            ]
            mock_storage.load_tasks.return_value = mock_tasks
            
            with patch('src.core.api.TodoistAPIClient', return_value=mock_client):
                with patch('src.core.api.FileTaskStorage', return_value=mock_storage):
                    api = TodoistPlannerAPI(config_file=config_file)
                    api.planning_service.storage = mock_storage
                    
                    tasks = api.load_cached_tasks("test.json")
                    
                    assert len(tasks) == 1
                    assert tasks[0].content == "Cached task"
                    assert tasks[0].duration == 20
                    mock_storage.load_tasks.assert_called_once_with("test.json")
    
    def test_generate_schedule(self):
        """Test generating schedule."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            
            mock_client = Mock()
            mock_storage = Mock()
            
            with patch('src.core.api.TodoistAPIClient', return_value=mock_client):
                with patch('src.core.api.FileTaskStorage', return_value=mock_storage):
                    api = TodoistPlannerAPI(config_file=config_file)
                    
                    tasks = [
                        Task(
                            id="1",
                            content="Test task",
                            description="",
                            project_id="proj1",
                            project_name="Test",
                            due_date="2025-09-29",
                            priority=4,
                            labels=[],
                            duration=15
                        )
                    ]
                    
                    schedule = api.generate_schedule(tasks=tasks, start_time_str="09:00")
                    
                    assert schedule is not None
                    assert schedule.total_tasks == 1
                    assert len(schedule.sessions) >= 1
    
    def test_update_config(self):
        """Test updating configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            
            mock_client = Mock()
            mock_storage = Mock()
            
            with patch('src.core.api.TodoistAPIClient', return_value=mock_client):
                with patch('src.core.api.FileTaskStorage', return_value=mock_storage):
                    api = TodoistPlannerAPI(config_file=config_file)
                    
                    # Update config
                    api.update_config(
                        pomodoro_work=30,
                        short_rest=10,
                        user_id="test_user_123"
                    )
                    
                    # Verify changes
                    config = api.config
                    assert config.pomodoro.pomodoro_work == 30
                    assert config.pomodoro.short_rest == 10
                    assert config.user_id == "test_user_123"