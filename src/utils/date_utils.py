"""Date and time utility functions."""

from datetime import datetime, time, timedelta
from typing import Optional

def parse_time_string(time_str: str) -> time:
    """Parse time string in HH:MM format."""
    try:
        return datetime.strptime(time_str, "%H:%M").time()
    except ValueError:
        raise ValueError(f"Invalid time format '{time_str}'. Expected HH:MM format.")

def get_current_time() -> time:
    """Get current time."""
    return datetime.now().time()

def format_time(time_obj: time) -> str:
    """Format time object as HH:MM string."""
    return time_obj.strftime("%H:%M")

def add_minutes_to_time(time_obj: time, minutes: int) -> time:
    """Add minutes to a time object."""
    dt = datetime.combine(datetime.today(), time_obj)
    dt = dt + timedelta(minutes=minutes)
    return dt.time()

def format_datetime(dt: datetime) -> str:
    """Format datetime object as readable string."""
    return dt.strftime("%Y-%m-%d %H:%M")

def is_today_or_overdue(due_date: str) -> bool:
    """Check if a task is due today or overdue."""
    try:
        task_date = datetime.fromisoformat(due_date.replace('Z', '+00:00')).date()
        today = datetime.now().date()
        return task_date <= today
    except (ValueError, AttributeError):
        return False