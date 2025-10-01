"""Tests for the migrate_tasks command."""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open
from src.commands.migrate_tasks_command import migrate_single_task, migrate_tasks_file, execute_migrate_tasks_command


class TestMigrateTasksCommand:
    """Test migrate_tasks command functionality."""
    
    def test_migrate_single_task_v1_to_v2(self):
        """Test migrating a single task from v1 to v2 format."""
        v1_task = {
            "id": "123",
            "content": "Test task",
            "description": "Test description",
            "project_id": "456",
            "project_name": "Test Project",
            "due_date": "2025-10-01",
            "priority": 4,
            "labels": ["test"],
            "duration": 30  # v1 format (integer)
        }
        
        v2_task = migrate_single_task(v1_task)
        
        # Check that duration was converted to object
        assert v2_task["duration"] == {"amount": 30, "unit": "minute"}
        
        # Check that new v2 fields were added
        assert v2_task["modified_at"] is None
        assert v2_task["is_completed"] is False
        assert v2_task["created_at"] is None
        
        # Check that existing fields are preserved
        assert v2_task["id"] == "123"
        assert v2_task["content"] == "Test task"
        assert v2_task["priority"] == 4
    
    def test_migrate_single_task_with_existing_duration_object(self):
        """Test migrating a task that already has duration as object."""
        task_with_duration_obj = {
            "id": "123",
            "content": "Test task",
            "duration": {"amount": 45, "unit": "minute"}
        }
        
        migrated_task = migrate_single_task(task_with_duration_obj)
        
        # Duration object should be preserved
        assert migrated_task["duration"] == {"amount": 45, "unit": "minute"}
        assert migrated_task["modified_at"] is None
        assert migrated_task["is_completed"] is False
    
    def test_migrate_single_task_no_duration(self):
        """Test migrating a task with no duration field."""
        task_no_duration = {
            "id": "123",
            "content": "Test task"
        }
        
        migrated_task = migrate_single_task(task_no_duration)
        
        # Should get default duration
        assert migrated_task["duration"] == {"amount": 15, "unit": "minute"}
        assert migrated_task["modified_at"] is None
        assert migrated_task["is_completed"] is False
    
    def test_migrate_single_task_with_created_at(self):
        """Test migrating a task with existing created_at field."""
        task_with_created_at = {
            "id": "123",
            "content": "Test task",
            "created_at": "2025-01-01T12:00:00.000000Z",
            "duration": 25
        }
        
        migrated_task = migrate_single_task(task_with_created_at)
        
        # created_at should be preserved
        assert migrated_task["created_at"] == "2025-01-01T12:00:00.000000Z"
        assert migrated_task["duration"] == {"amount": 25, "unit": "minute"}
    
    def test_migrate_tasks_file_success(self):
        """Test successful migration of tasks file."""
        # Create test data
        test_data = {
            "tasks": [
                {
                    "id": "123",
                    "content": "Task 1",
                    "duration": 20
                },
                {
                    "id": "456", 
                    "content": "Task 2",
                    "duration": 35
                }
            ],
            "total_count": 2
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            # Run migration
            migrate_tasks_file(temp_file)
            
            # Read migrated file
            with open(temp_file, 'r') as f:
                migrated_data = json.load(f)
            
            # Check schema version was added
            assert migrated_data["schema_version"] == "v2"
            assert "migrated_at" in migrated_data
            
            # Check tasks were migrated
            tasks = migrated_data["tasks"]
            assert len(tasks) == 2
            
            for task in tasks:
                assert isinstance(task["duration"], dict)
                assert task["modified_at"] is None
                assert task["is_completed"] is False
            
            # Check backup was created
            backup_path = Path(temp_file + ".bak")
            assert backup_path.exists()
            
        finally:
            # Cleanup
            Path(temp_file).unlink(missing_ok=True)
            Path(temp_file + ".bak").unlink(missing_ok=True)
    
    def test_migrate_tasks_file_not_found(self):
        """Test migration with non-existent file."""
        with patch('builtins.print') as mock_print:
            migrate_tasks_file("nonexistent.json")
            mock_print.assert_called_with("❌ File nonexistent.json not found.")
    
    def test_migrate_tasks_file_invalid_json(self):
        """Test migration with invalid JSON file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json content")
            temp_file = f.name
        
        try:
            with patch('builtins.print') as mock_print:
                migrate_tasks_file(temp_file)
                
                # Should print JSON error message
                calls = [str(call) for call in mock_print.call_args_list]
                assert any("Error reading JSON file" in call for call in calls)
                
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_migrate_tasks_file_no_tasks_array(self):
        """Test migration with file that doesn't have tasks array."""
        test_data = {"some_other_field": "value"}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            with patch('builtins.print') as mock_print:
                migrate_tasks_file(temp_file)
                mock_print.assert_called_with("❌ Invalid tasks.json format - 'tasks' array not found")
                
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    def test_execute_migrate_tasks_command(self):
        """Test the command execution function."""
        # Mock args object
        class MockArgs:
            file = "test_tasks.json"
        
        args = MockArgs()
        
        with patch('src.commands.migrate_tasks_command.migrate_tasks_file') as mock_migrate:
            with patch('builtins.print') as mock_print:
                execute_migrate_tasks_command(args)
                
                mock_migrate.assert_called_once_with("test_tasks.json")
                mock_print.assert_any_call("🔄 Starting migration to v2 schema...")
                mock_print.assert_any_call("✨ Migration completed!")
    
    def test_execute_migrate_tasks_command_default_file(self):
        """Test command execution with default file path."""
        # Mock args object without file attribute
        class MockArgs:
            pass
        
        args = MockArgs()
        
        with patch('src.commands.migrate_tasks_command.migrate_tasks_file') as mock_migrate:
            execute_migrate_tasks_command(args)
            mock_migrate.assert_called_once_with("tasks.json")