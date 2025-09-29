"""Test configuration management."""

import pytest
import tempfile
import os
import json
from src.core.config import ConfigManager, AppConfig, PomodoroConfig


class TestConfigManager:
    """Test ConfigManager class."""
    
    def test_default_config_creation(self):
        """Test that default config is created when no file exists."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            manager = ConfigManager(config_file)
            
            config = manager.config
            
            assert config.user_id is None
            assert config.pomodoro is not None
            assert config.pomodoro.task_duration == 15
            assert config.pomodoro.pomodoro_work == 25
            assert config.pomodoro.short_rest == 5
            assert config.pomodoro.long_rest == 15
            assert config.pomodoro.task_order == ["priority", "due_date", "duration"]
    
    def test_config_save_and_load(self):
        """Test saving and loading configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            manager = ConfigManager(config_file)
            
            # Modify config
            config = manager.config
            config.user_id = "test_user_123"
            config.pomodoro.task_duration = 20
            
            # Save config
            manager.save_config(config)
            
            # Create new manager and load
            new_manager = ConfigManager(config_file)
            loaded_config = new_manager.config
            
            assert loaded_config.user_id == "test_user_123"
            assert loaded_config.pomodoro.task_duration == 20
            assert loaded_config.pomodoro.pomodoro_work == 25  # Default preserved
    
    def test_update_user_id(self):
        """Test updating user ID."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            manager = ConfigManager(config_file)
            
            manager.update_user_id("new_user_456")
            
            assert manager.config.user_id == "new_user_456"
            
            # Verify it's saved to file
            new_manager = ConfigManager(config_file)
            assert new_manager.config.user_id == "new_user_456"
    
    def test_sort_tasks_by_config(self):
        """Test task sorting functionality."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            manager = ConfigManager(config_file)
            
            tasks = [
                {"id": "1", "content": "Task 1", "priority": 2, "due_date": "2025-09-25", "duration": 30},
                {"id": "2", "content": "Task 2", "priority": 4, "due_date": "2025-09-24", "duration": 15},
                {"id": "3", "content": "Task 3", "priority": 4, "due_date": "2025-09-23", "duration": 10},
            ]
            
            sorted_tasks = manager.sort_tasks_by_config(tasks)
            
            # Should be sorted by priority (desc), then due_date (asc), then duration (asc)
            assert sorted_tasks[0]["id"] == "3"  # priority 4, earliest date, shortest duration
            assert sorted_tasks[1]["id"] == "2"  # priority 4, later date
            assert sorted_tasks[2]["id"] == "1"  # priority 2
    
    def test_invalid_config_file(self):
        """Test handling of invalid config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "test_config.json")
            
            # Create invalid JSON file
            with open(config_file, 'w') as f:
                f.write("invalid json content")
            
            manager = ConfigManager(config_file)
            config = manager.config
            
            # Should fall back to defaults
            assert config.user_id is None
            assert config.pomodoro.task_duration == 15