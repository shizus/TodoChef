"""Tests for the edit_task command."""

import json
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, Mock
from src.commands.edit_task_command import (
    load_tasks_file, save_tasks_file, find_task_by_id, 
    update_task_fields, edit_tasks, execute_edit_task_command
)


class TestEditTaskCommand:
    """Test edit_task command functionality."""
    
    def test_find_task_by_id(self):
        """Test finding a task by ID."""
        tasks = [
            {"id": "123", "content": "Task 1"},
            {"id": "456", "content": "Task 2"}
        ]
        
        # Test finding existing task
        task = find_task_by_id(tasks, "123")
        assert task is not None
        assert task["content"] == "Task 1"
        
        # Test finding non-existent task
        task = find_task_by_id(tasks, "999")
        assert task is None
    
    def test_update_task_fields(self):
        """Test updating task fields with modified_at timestamp."""
        task = {
            "id": "123",
            "content": "Original content",
            "priority": 1,
            "modified_at": None
        }
        
        updates = {
            "content": "Updated content",
            "priority": 4
        }
        
        update_task_fields(task, updates)
        
        # Check fields were updated
        assert task["content"] == "Updated content"
        assert task["priority"] == 4
        
        # Check modified_at was set
        assert task["modified_at"] is not None
        assert task["modified_at"].endswith("Z")
        
        # Should be able to parse as datetime
        timestamp = task["modified_at"]
        # Remove the 'Z' suffix and parse
        iso_timestamp = timestamp.rstrip("Z")
        parsed_dt = datetime.fromisoformat(iso_timestamp)
        assert isinstance(parsed_dt, datetime)
    
    def test_edit_tasks_single_task(self):
        """Test editing a single task in tasks file."""
        test_data = {
            "schema_version": "v2",
            "tasks": [
                {
                    "id": "123",
                    "content": "Original content",
                    "priority": 1,
                    "due_date": "2025-01-01",
                    "duration": {"amount": 30, "unit": "minute"},
                    "modified_at": None
                },
                {
                    "id": "456",
                    "content": "Other task", 
                    "priority": 2,
                    "modified_at": None
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            # Edit task content and priority
            updates = {
                "content": "Updated content",
                "priority": 4
            }
            
            with patch('builtins.print'):  # Suppress print output
                edit_tasks(["123"], updates, temp_file)
            
            # Read updated file
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
            
            # Check task was updated
            task_123 = next(t for t in updated_data["tasks"] if t["id"] == "123")
            assert task_123["content"] == "Updated content"
            assert task_123["priority"] == 4
            assert task_123["modified_at"] is not None
            
            # Check other task was not modified
            task_456 = next(t for t in updated_data["tasks"] if t["id"] == "456")
            assert task_456["content"] == "Other task"
            assert task_456["modified_at"] is None
            
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_edit_tasks_multiple_tasks(self):
        """Test editing multiple tasks simultaneously."""
        test_data = {
            "schema_version": "v2",
            "tasks": [
                {
                    "id": "123",
                    "content": "Task 1",
                    "priority": 1,
                    "modified_at": None
                },
                {
                    "id": "456",
                    "content": "Task 2",
                    "priority": 1,
                    "modified_at": None
                },
                {
                    "id": "789",
                    "content": "Task 3",
                    "priority": 1,
                    "modified_at": None
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            # Edit multiple tasks
            updates = {"priority": 3}
            
            with patch('builtins.print'):  # Suppress print output
                edit_tasks(["123", "456"], updates, temp_file)
            
            # Read updated file
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
            
            # Check correct tasks were updated
            task_123 = next(t for t in updated_data["tasks"] if t["id"] == "123")
            task_456 = next(t for t in updated_data["tasks"] if t["id"] == "456")
            task_789 = next(t for t in updated_data["tasks"] if t["id"] == "789")
            
            assert task_123["priority"] == 3 and task_123["modified_at"] is not None
            assert task_456["priority"] == 3 and task_456["modified_at"] is not None
            assert task_789["priority"] == 1 and task_789["modified_at"] is None
            
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_edit_tasks_duration_update(self):
        """Test updating task duration."""
        test_data = {
            "schema_version": "v2",
            "tasks": [
                {
                    "id": "123",
                    "content": "Test task",
                    "duration": {"amount": 30, "unit": "minute"},
                    "modified_at": None
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            # Update duration
            updates = {"duration": {"amount": 45, "unit": "minute"}}
            
            with patch('builtins.print'):  # Suppress print output
                edit_tasks(["123"], updates, temp_file)
            
            # Read updated file
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
            
            task = updated_data["tasks"][0]
            assert task["duration"] == {"amount": 45, "unit": "minute"}
            assert task["modified_at"] is not None
            
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_edit_tasks_task_not_found(self):
        """Test editing non-existent task."""
        test_data = {
            "schema_version": "v2", 
            "tasks": [
                {
                    "id": "123",
                    "content": "Test task",
                    "modified_at": None
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            with patch('builtins.print') as mock_print:
                edit_tasks(["999"], {"content": "Updated"}, temp_file)
                
                # Should print warning about task not found
                calls = [str(call) for call in mock_print.call_args_list]
                assert any("Task not found: 999" in call for call in calls)
                
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_edit_tasks_file_not_found(self):
        """Test editing with non-existent file."""
        with patch('builtins.print') as mock_print:
            edit_tasks(["123"], {"content": "test"}, "nonexistent.json")
            
            # Should print error about file not found
            calls = [str(call) for call in mock_print.call_args_list]
            assert any("Error:" in call and "Tasks file not found" in call for call in calls)
    
    def test_edit_tasks_invalid_json(self):
        """Test editing with invalid JSON file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json")
            temp_file = f.name
        
        try:
            with patch('builtins.print') as mock_print:
                edit_tasks(["123"], {"content": "test"}, temp_file)
                
                # Should print JSON error
                calls = [str(call) for call in mock_print.call_args_list]
                assert any("Error reading JSON file" in call for call in calls)
                
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_execute_edit_task_command_success(self):
        """Test successful command execution."""
        # Mock args object
        class MockArgs:
            task_ids = ["123", "456"]
            file = "test_tasks.json"
            content = "Updated content"
            priority = 4
            due_date = "2025-12-25"
            duration = {"amount": 60, "unit": "minute"}
            description = "Updated description"
        
        args = MockArgs()
        
        with patch('src.commands.edit_task_command.edit_tasks') as mock_edit:
            with patch('builtins.print') as mock_print:
                execute_edit_task_command(args)
                
                # Check edit_tasks was called with correct parameters
                expected_updates = {
                    "content": "Updated content",
                    "priority": 4,
                    "due_date": "2025-12-25", 
                    "duration": {"amount": 60, "unit": "minute"},
                    "description": "Updated description"
                }
                
                mock_edit.assert_called_once_with(["123", "456"], expected_updates, "test_tasks.json")
                
                # Check appropriate print messages
                calls = [str(call) for call in mock_print.call_args_list]
                assert any("Editing" in call for call in calls)
    
    def test_execute_edit_task_command_minimal_args(self):
        """Test command execution with minimal arguments."""
        class MockArgs:
            task_ids = ["123"]
            file = "tasks.json"
            content = None
            priority = None
            due_date = None
            duration = None
            description = None
        
        args = MockArgs()
        
        with patch('builtins.print') as mock_print:
            execute_edit_task_command(args)
            
            # Should warn about no updates
            calls = [str(call) for call in mock_print.call_args_list]
            assert any("No updates specified" in call for call in calls)
    
    def test_update_task_fields_duration_conversion(self):
        """Test updating task with integer duration (v1 format)."""
        task = {
            "id": "123",
            "content": "Test task",
            "duration": {"amount": 30, "unit": "minute"},
            "modified_at": None
        }
        
        # Update with integer duration (should convert to v2 format)
        updates = {"duration": 45}
        
        update_task_fields(task, updates)
        
        # Should convert to v2 duration format
        assert task["duration"] == {"amount": 45, "unit": "minute"}
        assert task["modified_at"] is not None
    
    def test_load_and_save_tasks_file(self):
        """Test loading and saving tasks file."""
        test_data = {
            "schema_version": "v2",
            "tasks": [{"id": "123", "content": "Test task"}]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            # Test loading
            loaded_data = load_tasks_file(temp_file)
            assert loaded_data == test_data
            
            # Test saving
            modified_data = {
                "schema_version": "v2",
                "tasks": [{"id": "456", "content": "Modified task"}]
            }
            save_tasks_file(modified_data, temp_file)
            
            # Verify save worked
            with open(temp_file, 'r') as f:
                saved_data = json.load(f)
            assert saved_data == modified_data
            
        finally:
            Path(temp_file).unlink(missing_ok=True)