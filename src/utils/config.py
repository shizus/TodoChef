"""Configuration management utilities."""

import json
import os
from typing import Dict, Any, List

DEFAULT_CONFIG = {
    "task_duration": 15,
    "pomodoro_work": 25,
    "short_rest": 5,
    "long_rest": 15,
    "user_id": None,
    "task_order": ["priority", "due_date", "duration"]
}

CONFIG_FILE = "config.json"

def load_config() -> Dict[str, Any]:
    """Load configuration from config.json or create with defaults."""
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    
    try:
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
        
        # Ensure all required keys exist
        for key, default_value in DEFAULT_CONFIG.items():
            if key not in config:
                config[key] = default_value
        
        return config
    except (json.JSONDecodeError, IOError) as e:
        print(f"Warning: Could not load config.json ({e}). Using defaults.")
        return DEFAULT_CONFIG.copy()

def save_config(config: Dict[str, Any]) -> None:
    """Save configuration to config.json."""
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)
    except IOError as e:
        print(f"Warning: Could not save config.json ({e}).")

def get_config_value(key: str, cli_value: Any = None) -> Any:
    """Get configuration value, prioritizing CLI argument over config file."""
    if cli_value is not None:
        return cli_value
    
    config = load_config()
    return config.get(key, DEFAULT_CONFIG.get(key))

def sort_tasks_by_config(tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort tasks according to the order specified in config.json."""
    from datetime import datetime
    
    config = load_config()
    task_order = config.get('task_order', ['priority', 'due_date', 'duration'])
    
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