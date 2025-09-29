"""Configuration management for the core functionality."""

import json
import os
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class PomodoroConfig:
    """Configuration for Pomodoro scheduling."""
    task_duration: int = 15
    pomodoro_work: int = 25
    short_rest: int = 5
    long_rest: int = 15
    task_order: Optional[List[str]] = None
    
    def __post_init__(self):
        if self.task_order is None:
            self.task_order = ["priority", "due_date", "duration"]


@dataclass
class AppConfig:
    """Main application configuration."""
    user_id: Optional[str] = None
    pomodoro: Optional[PomodoroConfig] = None
    
    def __post_init__(self):
        if self.pomodoro is None:
            self.pomodoro = PomodoroConfig()


class ConfigManager:
    """Manages application configuration."""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self._config = None
    
    @property
    def config(self) -> AppConfig:
        """Get the current configuration."""
        if self._config is None:
            self._config = self.load_config()
        return self._config
    
    def load_config(self) -> AppConfig:
        """Load configuration from file or create default."""
        if not os.path.exists(self.config_file):
            config = AppConfig()
            self.save_config(config)
            return config
        
        try:
            with open(self.config_file, 'r') as f:
                data = json.load(f)
            
            # Handle nested pomodoro config
            pomodoro_data = data.get('pomodoro', {})
            pomodoro_config = PomodoroConfig(**pomodoro_data)
            
            config = AppConfig(
                user_id=data.get('user_id'),
                pomodoro=pomodoro_config
            )
            
            return config
            
        except (json.JSONDecodeError, TypeError) as e:
            print(f"Warning: Could not load config.json ({e}). Using defaults.")
            return AppConfig()
    
    def save_config(self, config: AppConfig) -> None:
        """Save configuration to file."""
        try:
            data = {
                'user_id': config.user_id,
                'pomodoro': asdict(config.pomodoro) if config.pomodoro else {}
            }
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=2)
        except IOError as e:
            print(f"Warning: Could not save config.json ({e}).")
    
    def update_user_id(self, user_id: str) -> None:
        """Update and save user ID."""
        self.config.user_id = user_id
        self.save_config(self.config)
    
    def sort_tasks_by_config(self, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Sort tasks according to the order specified in config."""
        if not self.config.pomodoro or not self.config.pomodoro.task_order:
            return tasks
            
        task_order = self.config.pomodoro.task_order
        
        def get_sort_key(task):
            """Generate sort key based on configuration (multiple criteria sort)."""
            keys = []
            
            for criterion in task_order:
                if criterion == 'priority':
                    # Higher priority (4) should come first, so use negative
                    priority = task.get('priority', 1)
                    keys.append(-priority)
                
                elif criterion == 'due_date':
                    # Earlier dates should come first
                    due_date_str = task.get('due_date', '')
                    if due_date_str:
                        try:
                            if 'T' in due_date_str:
                                due_date = datetime.fromisoformat(due_date_str.replace('Z', ''))
                            else:
                                due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                            keys.append(due_date.timestamp())
                        except (ValueError, AttributeError):
                            keys.append(float('inf'))  # Put unparseable dates at the end
                    else:
                        keys.append(float('inf'))  # Put tasks without due dates at the end
                
                elif criterion == 'duration':
                    # Shorter durations first
                    duration = task.get('duration', 15)
                    keys.append(duration)
                
                else:
                    # For unknown criteria, add a neutral value
                    keys.append(0)
            
            return tuple(keys)
        
        # Sort using all criteria at once (Python's sort is stable and handles multiple keys correctly)
        return sorted(tasks, key=get_sort_key)