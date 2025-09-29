"""Main API for the todoist planner core functionality."""

from typing import List, Optional
from datetime import time
from .config import ConfigManager, AppConfig
from .todoist_service import TodoistService, TodoistAPIClient, TodoistClientProtocol
from .planning_service import PlanningService, FileTaskStorage, TaskStorageProtocol
from ..types import Task, Schedule
from ..utils.date_utils import parse_time_string, get_current_time


class TodoistPlannerAPI:
    """Main API class for todoist planner functionality."""
    
    def __init__(
        self,
        config_file: str = "config.json",
        todoist_client: Optional[TodoistClientProtocol] = None,
        task_storage: Optional[TaskStorageProtocol] = None
    ):
        """Initialize the API with optional dependency injection."""
        self.config_manager = ConfigManager(config_file)
        
        # Use dependency injection or create default implementations
        if todoist_client is None:
            todoist_client = TodoistAPIClient()
        
        if task_storage is None:
            task_storage = FileTaskStorage(self.config_manager)
        
        self.todoist_service = TodoistService(todoist_client)
        self.planning_service = PlanningService(task_storage, self.config_manager)
    
    @property
    def config(self) -> AppConfig:
        """Get current configuration."""
        return self.config_manager.config
    
    def get_todays_tasks(self, save_to_file: bool = False, filename: str = "tasks.json") -> List[Task]:
        """Get today's and overdue tasks from Todoist."""
        tasks_data = self.todoist_service.get_todays_and_overdue_tasks(self.config_manager)
        
        tasks = []
        for task_data in tasks_data:
            task = Task.from_dict(task_data, task_data.get('project_name', 'Unknown'))
            # Preserve duration from task_data if available
            if 'duration' in task_data:
                task.duration = task_data['duration']
            tasks.append(task)
        
        if save_to_file:
            self.planning_service.storage.save_tasks(tasks, filename)
        
        return tasks
    
    def load_cached_tasks(self, filename: str = "tasks.json") -> List[Task]:
        """Load tasks from cached file."""
        return self.planning_service.load_tasks_from_file(filename)
    
    def generate_schedule(
        self,
        tasks: Optional[List[Task]] = None,
        filename: Optional[str] = None,
        start_time_str: Optional[str] = None,
        pomodoro_work: Optional[int] = None,
        short_rest: Optional[int] = None,
        long_rest: Optional[int] = None
    ) -> Schedule:
        """Generate a Pomodoro schedule."""
        # Load tasks if not provided
        if tasks is None:
            if filename:
                tasks = self.load_cached_tasks(filename)
            else:
                tasks = self.load_cached_tasks()
        
        if not tasks:
            raise ValueError("No tasks available for scheduling")
        
        # Parse start time
        if start_time_str:
            start_time = parse_time_string(start_time_str)
        else:
            start_time = get_current_time()
        
        return self.planning_service.generate_schedule(
            tasks=tasks,
            start_time=start_time,
            pomodoro_work=pomodoro_work,
            short_rest=short_rest,
            long_rest=long_rest
        )
    
    def save_schedule(self, schedule: Schedule, filename: str = "schedule.json") -> None:
        """Save schedule to file."""
        self.planning_service.save_schedule_to_file(schedule, filename)
    
    def load_schedule(self, filename: str = "schedule.json") -> Optional[Schedule]:
        """Load schedule from file."""
        import json
        import os
        
        if not os.path.exists(filename):
            return None
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Reconstruct schedule from data
            sessions = []
            for session_data in data.get('sessions', []):
                from datetime import datetime
                
                start_time = datetime.strptime(session_data['start_time'], '%H:%M').time()
                end_time = datetime.strptime(session_data['end_time'], '%H:%M').time()
                
                session = {
                    'start_time': start_time,
                    'end_time': end_time,
                    'session_type': session_data['session_type'],
                    'task_id': session_data.get('task_id'),
                    'task_content': session_data.get('task_content')
                }
                sessions.append(session)
            
            # This is a simplified return for now - in a real implementation
            # you'd want to properly reconstruct PomodoroSession objects
            return None
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"Error loading schedule: {e}")
            return None
    
    def update_config(self, **kwargs) -> None:
        """Update configuration values."""
        config = self.config_manager.config
        
        # Ensure pomodoro config exists
        if config.pomodoro is None:
            from .config import PomodoroConfig
            config.pomodoro = PomodoroConfig()
        
        # Update pomodoro settings
        if 'task_duration' in kwargs:
            config.pomodoro.task_duration = kwargs['task_duration']
        if 'pomodoro_work' in kwargs:
            config.pomodoro.pomodoro_work = kwargs['pomodoro_work']
        if 'short_rest' in kwargs:
            config.pomodoro.short_rest = kwargs['short_rest']
        if 'long_rest' in kwargs:
            config.pomodoro.long_rest = kwargs['long_rest']
        if 'task_order' in kwargs:
            config.pomodoro.task_order = kwargs['task_order']
        
        # Update user settings
        if 'user_id' in kwargs:
            config.user_id = kwargs['user_id']
        
        self.config_manager.save_config(config)