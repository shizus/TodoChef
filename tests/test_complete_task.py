"""Tests for the complete_task command."""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock, AsyncMock
from src.commands.complete_task_command import (
    load_tasks_file, save_tasks_file, find_task_by_id, 
    complete_tasks, execute_complete_task_command
)


class TestCompleteTaskCommand:
    """Test complete_task command functionality."""
    
    def test_find_task_by_id(self):
        """Test finding a task by ID."""
        tasks = [
            {"id": "123", "content": "Task 1", "is_completed": False},
            {"id": "456", "content": "Task 2", "is_completed": True}
        ]
        
        # Test finding existing task
        task = find_task_by_id(tasks, "123")
        assert task is not None
        assert task["content"] == "Task 1"
        assert task["is_completed"] is False
        
        # Test finding non-existent task
        task = find_task_by_id(tasks, "999")
        assert task is None
    
    def test_load_and_save_tasks_file(self):
        """Test loading and saving tasks file."""
        test_data = {
            "schema_version": "v2",
            "tasks": [
                {
                    "id": "123", 
                    "content": "Test task",
                    "is_completed": False
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            # Test loading
            loaded_data = load_tasks_file(temp_file)
            assert loaded_data == test_data
            
            # Test saving modified data
            loaded_data["tasks"][0]["is_completed"] = True
            save_tasks_file(loaded_data, temp_file)
            
            # Verify save worked
            with open(temp_file, 'r') as f:
                saved_data = json.load(f)
            assert saved_data["tasks"][0]["is_completed"] is True
            
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    @patch('src.commands.complete_task_command.TodoistPlannerAPI')
    def test_complete_tasks_success(self, mock_api_class):
        """Test successful task completion."""
        # Mock API instance
        mock_api = Mock()
        mock_api.complete_task = Mock(return_value=True)
        mock_api_class.return_value = mock_api
        
        test_data = {
            "schema_version": "v2",
            "tasks": [
                {
                    "id": "123",
                    "content": "Test task",
                    "is_completed": False
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            with patch('builtins.print'):  # Suppress print output
                complete_tasks(["123"], temp_file)
            
            # Check that API complete_task was called
            mock_api.complete_task.assert_called_once_with("123")
            
            # Read updated file
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
            
            # Check task was marked as completed
            task = updated_data["tasks"][0]
            assert task["is_completed"] is True
            
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    @patch('src.commands.complete_task_command.TodoistPlannerAPI')
    def test_complete_tasks_api_failure(self, mock_api_class):
        """Test task completion with API failure."""
        # Mock API instance that fails
        mock_api = Mock()
        mock_api.complete_task = Mock(side_effect=Exception("API Error"))
        mock_api_class.return_value = mock_api
        
        test_data = {
            "schema_version": "v2",
            "tasks": [
                {
                    "id": "123",
                    "content": "Test task",
                    "is_completed": False
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            with patch('builtins.print') as mock_print:
                complete_tasks(["123"], temp_file)
            
            # Check that API complete_task was called
            mock_api.complete_task.assert_called_once_with("123")
            
            # Read file - task should NOT be marked as completed
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
            
            task = updated_data["tasks"][0]
            assert task["is_completed"] is False  # Should remain false due to API error
            
            # Should print error message
            calls = [str(call) for call in mock_print.call_args_list]
            assert any("Error completing task 123" in call for call in calls)
            
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    @patch('src.commands.complete_task_command.TodoistPlannerAPI')  
    def test_complete_tasks_task_not_found(self, mock_api_class):
        """Test completing non-existent task."""
        mock_api = Mock()
        mock_api_class.return_value = mock_api
        
        test_data = {
            "schema_version": "v2",
            "tasks": [
                {
                    "id": "123",
                    "content": "Test task",
                    "is_completed": False
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            with patch('builtins.print') as mock_print:
                complete_tasks(["999"], temp_file)
            
            # API should not be called for non-existent task
            mock_api.complete_task.assert_not_called()
            
            # Should print task not found message
            calls = [str(call) for call in mock_print.call_args_list]
            assert any("Task not found locally: 999" in call for call in calls)
            
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_execute_complete_task_command_success(self):
        """Test successful command execution."""
        # Mock args object
        class MockArgs:
            task_ids = ["123", "456"]
            file = "test_tasks.json"
        
        args = MockArgs()
        
        with patch('src.commands.complete_task_command.complete_tasks') as mock_complete:
            with patch('builtins.print') as mock_print:
                execute_complete_task_command(args)
                
                # Check that complete_tasks was called with correct parameters
                mock_complete.assert_called_once_with(["123", "456"], "test_tasks.json")
                
                # Check appropriate print messages
                calls = [str(call) for call in mock_print.call_args_list]
                assert any("Marking" in call and "task(s) as complete" in call for call in calls)
    
    def test_execute_complete_task_command_default_file(self):
        """Test command execution with default file path."""
        class MockArgs:
            task_ids = ["123"]
            # No file attribute - should use default
        
        args = MockArgs()
        
        with patch('src.commands.complete_task_command.complete_tasks') as mock_complete:
            execute_complete_task_command(args)
            
            # Should use default file path
            mock_complete.assert_called_once_with(["123"], "tasks.json")
    
    @patch('src.commands.complete_task_command.TodoistPlannerAPI')
    def test_complete_tasks_file_not_found(self, mock_api_class):
        """Test completing tasks with non-existent file."""
        mock_api = Mock()
        mock_api_class.return_value = mock_api
        
        with patch('builtins.print') as mock_print:
            complete_tasks(["123"], "nonexistent.json")
            
            # Should print error about file not found
            calls = [str(call) for call in mock_print.call_args_list]
            assert any("Error:" in call and "Tasks file not found" in call for call in calls)
    
    @patch('src.commands.complete_task_command.TodoistPlannerAPI')
    def test_complete_tasks_invalid_json(self, mock_api_class):
        """Test completing tasks with invalid JSON file."""
        mock_api = Mock()
        mock_api_class.return_value = mock_api
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json")
            temp_file = f.name
        
        try:
            with patch('builtins.print') as mock_print:
                complete_tasks(["123"], temp_file)
                
                # Should print JSON error
                calls = [str(call) for call in mock_print.call_args_list]
                assert any("Error reading JSON file" in call for call in calls)
                
        finally:
            Path(temp_file).unlink(missing_ok=True)