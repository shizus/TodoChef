"""Test planning service functionality."""

import tempfile
import os
from datetime import time
from unittest.mock import Mock
from src.core.planning_service import PlanningService, FileTaskStorage
from src.core.config import ConfigManager
from src.types import Task, Schedule


class MockTaskStorage:
    """Mock task storage for testing."""
    
    def __init__(self):
        self.tasks = []
        self.saved_tasks = []
        self.saved_schedules = []
    
    def load_tasks(self, filename):
        return self.tasks
    
    def save_tasks(self, tasks, filename):
        self.saved_tasks = tasks
    
    def save_schedule(self, schedule, filename):
        self.saved_schedules.append(schedule)


class TestPlanningService:
    """Test PlanningService class."""
    
    def test_generate_schedule_single_task(self):
        """Test generating schedule for a single short task."""
        storage = MockTaskStorage()
        config_manager = Mock()
        config_manager.config.pomodoro.pomodoro_work = 25
        config_manager.config.pomodoro.short_rest = 5
        config_manager.config.pomodoro.long_rest = 15
        
        service = PlanningService(storage, config_manager)
        
        tasks = [
            Task(
                id="1",
                content="Short task",
                description="",
                project_id="proj1",
                project_name="Test",
                due_date="2025-09-29",
                priority=4,
                labels=[],
                duration=15
            )
        ]
        
        schedule = service.generate_schedule(tasks, time(9, 0))
        
        # Should have 1 work session, no rest (since it's the only task)
        assert len(schedule.sessions) == 1
        assert schedule.sessions[0].session_type == 'work'
        assert schedule.sessions[0].start_time == time(9, 0)
        assert schedule.sessions[0].end_time == time(9, 25)
        assert schedule.total_work_sessions == 1
        assert schedule.total_tasks == 1
    
    def test_generate_schedule_multiple_tasks(self):
        """Test generating schedule for multiple tasks."""
        storage = MockTaskStorage()
        config_manager = Mock()
        config_manager.config.pomodoro.pomodoro_work = 25
        config_manager.config.pomodoro.short_rest = 5
        config_manager.config.pomodoro.long_rest = 15
        
        service = PlanningService(storage, config_manager)
        
        tasks = [
            Task(
                id="1",
                content="Task 1",
                description="",
                project_id="proj1", 
                project_name="Test",
                due_date="2025-09-29",
                priority=4,
                labels=[],
                duration=10
            ),
            Task(
                id="2",
                content="Task 2",
                description="",
                project_id="proj1",
                project_name="Test", 
                due_date="2025-09-29",
                priority=3,
                labels=[],
                duration=30
            )
        ]
        
        schedule = service.generate_schedule(tasks, time(9, 0))
        
        # Should have multiple sessions with breaks
        work_sessions = [s for s in schedule.sessions if s.session_type == 'work']
        rest_sessions = [s for s in schedule.sessions if s.session_type in ['short_rest', 'long_rest']]
        
        assert len(work_sessions) == 2  # Task 1 completes in first pomodoro, Task 2 needs second
        assert len(rest_sessions) == 1  # One break between pomodoros
        assert schedule.total_work_sessions == 2
        assert schedule.total_tasks == 2
    
    def test_generate_schedule_long_task(self):
        """Test generating schedule for a task longer than one pomodoro."""
        storage = MockTaskStorage()
        config_manager = Mock()
        config_manager.config.pomodoro.pomodoro_work = 25
        config_manager.config.pomodoro.short_rest = 5
        config_manager.config.pomodoro.long_rest = 15
        
        service = PlanningService(storage, config_manager)
        
        tasks = [
            Task(
                id="1",
                content="Long task",
                description="",
                project_id="proj1",
                project_name="Test",
                due_date="2025-09-29",
                priority=4,
                labels=[],
                duration=60  # Needs 3 pomodoros
            )
        ]
        
        schedule = service.generate_schedule(tasks, time(9, 0))
        
        work_sessions = [s for s in schedule.sessions if s.session_type == 'work']
        
        # Should split long task across multiple pomodoros
        assert len(work_sessions) == 3
        assert all(session.task.id == "1" for session in work_sessions)
        assert schedule.total_work_sessions == 3
        assert schedule.total_tasks == 1


class TestFileTaskStorage:
    """Test FileTaskStorage class."""
    
    def test_load_tasks_nonexistent_file(self):
        """Test loading tasks from nonexistent file."""
        config_manager = Mock()
        storage = FileTaskStorage(config_manager)
        
        tasks = storage.load_tasks("nonexistent.json")
        
        assert tasks == []
    
    def test_save_and_load_tasks(self):
        """Test saving and loading tasks."""
        with tempfile.TemporaryDirectory() as temp_dir:
            filename = os.path.join(temp_dir, "test_tasks.json")
            config_manager = Mock()
            config_manager.sort_tasks_by_config = Mock(side_effect=lambda x: x)
            
            storage = FileTaskStorage(config_manager)
            
            tasks = [
                Task(
                    id="1",
                    content="Test task",
                    description="Test description",
                    project_id="proj1",
                    project_name="Test Project",
                    due_date="2025-09-29",
                    priority=4,
                    labels=["label1"],
                    duration=20
                )
            ]
            
            # Save tasks
            storage.save_tasks(tasks, filename)
            
            # Load tasks
            loaded_tasks = storage.load_tasks(filename)
            
            assert len(loaded_tasks) == 1
            assert loaded_tasks[0].id == "1"
            assert loaded_tasks[0].content == "Test task"
            assert loaded_tasks[0].duration == 20