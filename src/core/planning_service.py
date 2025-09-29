"""Core planning service for Pomodoro scheduling."""

import json
import os
from datetime import datetime, time
from typing import List, Dict, Any, Optional, Protocol
from ..types import Task, PomodoroSession, Schedule
from ..utils.date_utils import add_minutes_to_time


class TaskStorageProtocol(Protocol):
    """Protocol for task storage implementations."""
    
    def load_tasks(self, filename: str) -> List[Task]:
        """Load tasks from storage."""
        ...
    
    def save_tasks(self, tasks: List[Task], filename: str) -> None:
        """Save tasks to storage."""
        ...
    
    def save_schedule(self, schedule: Schedule, filename: str) -> None:
        """Save schedule to storage."""
        ...


class FileTaskStorage:
    """File-based task storage implementation."""
    
    def __init__(self, config_manager):
        self.config_manager = config_manager
    
    def load_tasks(self, filename: str = "tasks.json") -> List[Task]:
        """Load tasks from JSON file and apply sorting."""
        if not os.path.exists(filename):
            return []
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            task_list = data.get('tasks', []) if isinstance(data, dict) else data
            
            # Apply sorting to the raw task data first
            sorted_task_list = self.config_manager.sort_tasks_by_config(task_list)
            
            tasks = []
            for task_data in sorted_task_list:
                task = Task(
                    id=task_data['id'],
                    content=task_data['content'],
                    description=task_data.get('description', ''),
                    project_id=task_data.get('project_id', ''),
                    project_name=task_data.get('project_name', 'Unknown'),
                    due_date=task_data.get('due_date', ''),
                    priority=task_data.get('priority', 1),
                    labels=task_data.get('labels', []),
                    duration=task_data.get('duration', 15)
                )
                tasks.append(task)
            
            return tasks
            
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error reading tasks file: {e}")
            return []
    
    def save_tasks(self, tasks: List[Task], filename: str = "tasks.json") -> None:
        """Save tasks to JSON file."""
        # Load existing tasks if file exists to preserve durations
        existing_tasks = {}
        if os.path.exists(filename):
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
                    if isinstance(existing_data, dict) and 'tasks' in existing_data:
                        for task_data in existing_data['tasks']:
                            existing_tasks[task_data['id']] = task_data.get('duration', 15)
            except (json.JSONDecodeError, KeyError):
                pass  # Ignore errors, start fresh
        
        # Update task durations from existing data
        for task in tasks:
            if task.id in existing_tasks:
                task.duration = existing_tasks[task.id]
        
        # Prepare data for saving
        tasks_data = {
            'tasks': [task.to_dict() for task in tasks],
            'total_count': len(tasks),
            'created_at': json.dumps({"$date": {"$numberLong": str(int(datetime.now().timestamp() * 1000))}}),
            'note': 'You can edit the duration field for individual tasks (in minutes)'
        }
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(tasks_data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            raise Exception(f"Error saving tasks file: {e}")
    
    def save_schedule(self, schedule: Schedule, filename: str = "schedule.json") -> None:
        """Save schedule to JSON file."""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(schedule.to_dict(), f, indent=2, ensure_ascii=False)
        except IOError as e:
            raise Exception(f"Error saving schedule: {e}")


class PlanningService:
    """Core service for Pomodoro planning."""
    
    def __init__(self, storage: TaskStorageProtocol, config_manager):
        self.storage = storage
        self.config_manager = config_manager
    
    def generate_schedule(
        self,
        tasks: List[Task],
        start_time: time,
        pomodoro_work: Optional[int] = None,
        short_rest: Optional[int] = None,
        long_rest: Optional[int] = None
    ) -> Schedule:
        """Generate a Pomodoro schedule for the given tasks."""
        config = self.config_manager.config.pomodoro
        
        # Use provided values or fall back to config
        pomodoro_work = pomodoro_work or config.pomodoro_work
        short_rest = short_rest or config.short_rest
        long_rest = long_rest or config.long_rest
        
        sessions = []
        current_time = start_time
        pomodoro_count = 0
        task_queue = tasks.copy()
        current_task = None
        current_task_remaining = 0
        
        while task_queue or current_task_remaining > 0:
            pomodoro_count += 1
            
            # Work session
            work_start = current_time
            work_end = add_minutes_to_time(current_time, pomodoro_work)
            
            # Determine which task(s) to work on in this pomodoro
            pomodoro_remaining = pomodoro_work
            tasks_in_pomodoro = []
            
            while pomodoro_remaining > 0 and (current_task_remaining > 0 or task_queue):
                # Get current task if we don't have one
                if current_task_remaining <= 0 and task_queue:
                    current_task = task_queue.pop(0)
                    current_task_remaining = current_task.duration
                
                if current_task and current_task_remaining > 0:
                    # How much time to spend on this task in this pomodoro
                    time_on_task = min(current_task_remaining, pomodoro_remaining)
                    
                    tasks_in_pomodoro.append({
                        'task': current_task,
                        'time': time_on_task
                    })
                    
                    current_task_remaining -= time_on_task
                    pomodoro_remaining -= time_on_task
                    
                    # If task is finished, clear current task
                    if current_task_remaining <= 0:
                        current_task = None
                else:
                    break
            
            # Create work session (use primary task for session info)
            if tasks_in_pomodoro:
                primary_task = tasks_in_pomodoro[0]['task']
                work_session = PomodoroSession(
                    start_time=work_start,
                    end_time=work_end,
                    session_type='work',
                    task=primary_task,
                    task_id=primary_task.id,
                    tasks_in_pomodoro=tasks_in_pomodoro
                )
                sessions.append(work_session)
            
            current_time = work_end
            
            # Don't add rest if this was the last work session
            if not task_queue and current_task_remaining <= 0:
                break
            
            # Rest session
            if pomodoro_count % 4 == 0:
                # Long rest every 4 pomodoros
                rest_duration = long_rest
                rest_type = 'long_rest'
            else:
                # Short rest
                rest_duration = short_rest
                rest_type = 'short_rest'
            
            rest_start = current_time
            rest_end = add_minutes_to_time(current_time, rest_duration)
            
            rest_session = PomodoroSession(
                start_time=rest_start,
                end_time=rest_end,
                session_type=rest_type
            )
            sessions.append(rest_session)
            
            current_time = rest_end
        
        return Schedule(
            sessions=sessions,
            created_at=datetime.now().isoformat(),
            total_work_sessions=len([s for s in sessions if s.session_type == 'work']),
            total_tasks=len(tasks)
        )
    
    def load_tasks_from_file(self, filename: str = "tasks.json") -> List[Task]:
        """Load tasks from file."""
        return self.storage.load_tasks(filename)
    
    def save_schedule_to_file(self, schedule: Schedule, filename: str = "schedule.json") -> None:
        """Save schedule to file."""
        self.storage.save_schedule(schedule, filename)