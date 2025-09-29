"""Type definitions for the Todoist planner application."""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import time

@dataclass
class Task:
    """Represents a Todoist task."""
    id: str
    content: str
    description: str
    project_id: str
    project_name: str
    due_date: str
    priority: int
    labels: List[str]
    duration: int = 15  # Default duration in minutes
    
    @classmethod
    def from_dict(cls, task_data: Dict[str, Any], project_name: str = "Unknown") -> 'Task':
        """Create Task instance from Todoist API response."""
        return cls(
            id=task_data['id'],
            content=task_data['content'],
            description=task_data.get('description', ''),
            project_id=task_data.get('project_id', ''),
            project_name=project_name,
            due_date=task_data.get('due', {}).get('date', ''),
            priority=task_data.get('priority', 1),
            labels=task_data.get('labels', [])
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert Task to dictionary."""
        return {
            'id': self.id,
            'content': self.content,
            'description': self.description,
            'project_id': self.project_id,
            'project_name': self.project_name,
            'due_date': self.due_date,
            'priority': self.priority,
            'labels': self.labels,
            'duration': self.duration
        }

@dataclass
class PomodoroSession:
    """Represents a Pomodoro work session."""
    start_time: time
    end_time: time
    session_type: str  # 'work', 'short_rest', 'long_rest'
    task: Optional[Task] = None
    task_id: Optional[str] = None
    tasks_in_pomodoro: Optional[List[Dict[str, Any]]] = None  # List of {'task': Task, 'time': int}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert PomodoroSession to dictionary."""
        result = {
            'start_time': self.start_time.strftime('%H:%M'),
            'end_time': self.end_time.strftime('%H:%M'),
            'session_type': self.session_type,
            'task_id': self.task_id,
            'task_content': self.task.content if self.task else None
        }
        
        if self.tasks_in_pomodoro:
            result['tasks_in_pomodoro'] = [
                {
                    'task_id': task_info['task'].id,
                    'task_content': task_info['task'].content,
                    'time_allocated': task_info['time']
                }
                for task_info in self.tasks_in_pomodoro
            ]
        
        return result

@dataclass
class Schedule:
    """Represents a complete Pomodoro schedule."""
    sessions: List[PomodoroSession]
    created_at: str
    total_work_sessions: int
    total_tasks: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert Schedule to dictionary."""
        return {
            'sessions': [session.to_dict() for session in self.sessions],
            'created_at': self.created_at,
            'total_work_sessions': self.total_work_sessions,
            'total_tasks': self.total_tasks
        }