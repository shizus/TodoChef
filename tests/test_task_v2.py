"""Tests for the updated Task type with v2 schema support."""

import pytest
from datetime import datetime
from src.types import Task


class TestTaskV2Schema:
    """Test Task class with v2 schema features."""
    
    def test_task_initialization_with_defaults(self):
        """Test task creation with default v2 fields."""
        task = Task(
            id="123",
            content="Test task",
            description="Test description",
            project_id="456",
            project_name="Test Project",
            due_date="2025-10-01",
            priority=4,
            labels=["test"]
        )
        
        assert task.id == "123"
        assert task.content == "Test task"
        assert task.duration == {"amount": 15, "unit": "minute"}
        assert task.created_at is None
        assert task.modified_at is None
        assert task.is_completed is False
    
    def test_task_initialization_with_v2_fields(self):
        """Test task creation with explicit v2 fields."""
        created_at = "2025-01-01T12:00:00.000000Z"
        modified_at = "2025-01-02T12:00:00.000000Z"
        duration = {"amount": 30, "unit": "minute"}
        
        task = Task(
            id="123",
            content="Test task",
            description="Test description", 
            project_id="456",
            project_name="Test Project",
            due_date="2025-10-01",
            priority=4,
            labels=["test"],
            duration=duration,
            created_at=created_at,
            modified_at=modified_at,
            is_completed=True
        )
        
        assert task.duration == duration
        assert task.created_at == created_at
        assert task.modified_at == modified_at
        assert task.is_completed is True
    
    def test_from_dict_v1_format(self):
        """Test creating task from v1 format (integer duration)."""
        task_data = {
            "id": "123",
            "content": "Test task",
            "description": "Test description",
            "project_id": "456",
            "due_date": "2025-10-01",
            "priority": 4,
            "labels": ["test"],
            "duration": 25  # v1 format
        }
        
        task = Task.from_dict(task_data, "Test Project")
        
        assert task.id == "123"
        assert task.content == "Test task"
        assert task.duration == {"amount": 25, "unit": "minute"}
        assert task.created_at is None
        assert task.modified_at is None
        assert task.is_completed is False
    
    def test_from_dict_v2_format(self):
        """Test creating task from v2 format (object duration)."""
        task_data = {
            "id": "123",
            "content": "Test task",
            "description": "Test description",
            "project_id": "456",
            "due_date": "2025-10-01",
            "priority": 4,
            "labels": ["test"],
            "duration": {"amount": 45, "unit": "minute"},
            "created_at": "2025-01-01T12:00:00.000000Z",
            "modified_at": "2025-01-02T12:00:00.000000Z",
            "is_completed": True
        }
        
        task = Task.from_dict(task_data, "Test Project")
        
        assert task.duration == {"amount": 45, "unit": "minute"}
        assert task.created_at == "2025-01-01T12:00:00.000000Z"
        assert task.modified_at == "2025-01-02T12:00:00.000000Z"
        assert task.is_completed is True
    
    def test_from_dict_with_due_object(self):
        """Test creating task from API response with due object."""
        task_data = {
            "id": "123",
            "content": "Test task",
            "description": "Test description",
            "project_id": "456",
            "due": {"date": "2025-10-01"},
            "priority": 4,
            "labels": ["test"],
            "duration": {"amount": 20, "unit": "minute"}
        }
        
        task = Task.from_dict(task_data, "Test Project")
        
        assert task.due_date == "2025-10-01"
    
    def test_to_dict_v2_format(self):
        """Test converting task to v2 dictionary format."""
        task = Task(
            id="123",
            content="Test task",
            description="Test description",
            project_id="456",
            project_name="Test Project",
            due_date="2025-10-01",
            priority=4,
            labels=["test"],
            duration={"amount": 30, "unit": "minute"},
            created_at="2025-01-01T12:00:00.000000Z",
            modified_at="2025-01-02T12:00:00.000000Z",
            is_completed=True
        )
        
        task_dict = task.to_dict()
        
        expected = {
            'id': "123",
            'content': "Test task",
            'description': "Test description",
            'project_id': "456",
            'project_name': "Test Project",
            'due_date': "2025-10-01",
            'priority': 4,
            'labels': ["test"],
            'duration': {"amount": 30, "unit": "minute"},
            'created_at': "2025-01-01T12:00:00.000000Z",
            'modified_at': "2025-01-02T12:00:00.000000Z",
            'is_completed': True
        }
        
        assert task_dict == expected
    
    def test_get_duration_minutes(self):
        """Test backward compatibility method for getting duration in minutes."""
        # Test with v2 format
        task = Task(
            id="123",
            content="Test task",
            description="",
            project_id="456",
            project_name="Test Project",
            due_date="2025-10-01",
            priority=4,
            labels=[],
            duration={"amount": 45, "unit": "minute"}
        )
        
        assert task.get_duration_minutes() == 45
        
        # Test with None duration (should default to 15)
        task.duration = None
        assert task.get_duration_minutes() == 15
    
    def test_task_equality(self):
        """Test task equality comparison."""
        task1 = Task(
            id="123",
            content="Test task",
            description="Test description",
            project_id="456",
            project_name="Test Project",
            due_date="2025-10-01",
            priority=4,
            labels=["test"]
        )
        
        task2 = Task(
            id="123",
            content="Test task",
            description="Test description", 
            project_id="456",
            project_name="Test Project",
            due_date="2025-10-01",
            priority=4,
            labels=["test"]
        )
        
        assert task1 == task2
        
        # Change one field
        task2.content = "Different task"
        assert task1 != task2