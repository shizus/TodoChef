"""Plan command implementation."""

import json
import os
from datetime import datetime, time
from typing import List, Dict, Any
from ..utils.config import get_config_value, sort_tasks_by_config
from ..utils.date_utils import parse_time_string, get_current_time, add_minutes_to_time, format_time
from ..types import Task, PomodoroSession, Schedule

def execute(args) -> None:
    """Execute the plan command."""
    try:
        # Load tasks from tasks.json
        tasks = load_tasks_from_file()
        if not tasks:
            print("No tasks found. Please run 'todoist_planner list --save' first.")
            return
        
        # Get configuration values (CLI args override config file)
        task_duration = get_config_value('task_duration', args.task_duration)
        pomodoro_work = get_config_value('pomodoro_work', args.pomodoro_work)
        short_rest = get_config_value('short_rest', args.short_rest)
        long_rest = get_config_value('long_rest', args.long_rest)
        
        # Parse start time
        if args.start_time:
            start_time = parse_time_string(args.start_time)
        else:
            start_time = get_current_time()
        
        print(f"🍅 Planning Pomodoro schedule...")
        print(f"📋 Tasks to schedule: {len(tasks)}")
        print(f"⏱️  Default task duration: {task_duration} minutes")
        print(f"🍅 Pomodoro work period: {pomodoro_work} minutes")
        print(f"☕ Short rest: {short_rest} minutes")
        print(f"🛌 Long rest: {long_rest} minutes")
        print(f"🕐 Starting at: {format_time(start_time)}")
        print()
        
        # Generate schedule
        schedule = generate_pomodoro_schedule(
            tasks, start_time, task_duration, pomodoro_work, short_rest, long_rest
        )
        
        # Display schedule
        display_schedule(schedule)
        
        # Save schedule
        save_schedule_to_file(schedule)
        
    except Exception as e:
        print(f"Error generating plan: {e}")
        raise

def load_tasks_from_file(filename: str = "tasks.json") -> List[Task]:
    """Load tasks from JSON file and apply sorting."""
    if not os.path.exists(filename):
        return []
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        task_list = data.get('tasks', []) if isinstance(data, dict) else data
        
        # Apply sorting to the raw task data first
        sorted_task_list = sort_tasks_by_config(task_list)
        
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

def generate_pomodoro_schedule(
    tasks: List[Task], 
    start_time: time, 
    default_duration: int,
    pomodoro_work: int, 
    short_rest: int, 
    long_rest: int
) -> Schedule:
    """Generate a Pomodoro schedule for the given tasks."""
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

def display_schedule(schedule: Schedule) -> None:
    """Display the generated schedule."""
    print("📅 Generated Pomodoro Schedule:")
    print("=" * 80)
    
    work_sessions = 0
    
    for i, session in enumerate(schedule.sessions, 1):
        if session.session_type == 'work':
            work_sessions += 1
            icon = "🍅"
            if hasattr(session, 'tasks_in_pomodoro') and session.tasks_in_pomodoro:
                # Multiple tasks in this pomodoro
                task_descriptions = []
                for task_info in session.tasks_in_pomodoro:
                    task = task_info['task']
                    time_spent = task_info['time']
                    if time_spent >= task.duration:
                        task_descriptions.append(f"{task.content} ✅")
                    else:
                        task_descriptions.append(f"{task.content} ({time_spent}/{task.duration}min)")
                task_info = f" - {' → '.join(task_descriptions)}"
            elif session.task:
                # Single task (fallback for existing sessions)
                task_content = session.task.content
                task_duration = session.task.duration
                if task_duration <= 25:
                    task_info = f" - {task_content} ✅"
                else:
                    task_info = f" - {task_content} (25/{task_duration}min)"
            else:
                task_info = ""
        elif session.session_type == 'short_rest':
            icon = "☕"
            task_info = " - Short Break"
        else:  # long_rest
            icon = "🛌"
            task_info = " - Long Break"
        
        print(f"{i:2d}. {icon} {format_time(session.start_time)} - {format_time(session.end_time)}{task_info}")
    
    print("=" * 80)
    print(f"📊 Summary:")
    print(f"   • Total sessions: {len(schedule.sessions)}")
    print(f"   • Work sessions: {schedule.total_work_sessions}")
    print(f"   • Tasks to complete: {schedule.total_tasks}")
    
    if schedule.sessions:
        total_time = (
            datetime.combine(datetime.today(), schedule.sessions[-1].end_time) -
            datetime.combine(datetime.today(), schedule.sessions[0].start_time)
        )
        print(f"   • Total time: {total_time}")
        
        # Count completed tasks from the schedule
        completed_tasks = 0
        for session in schedule.sessions:
            if session.session_type == 'work':
                if hasattr(session, 'tasks_in_pomodoro') and session.tasks_in_pomodoro:
                    for task_info in session.tasks_in_pomodoro:
                        if task_info['time'] >= task_info['task'].duration:
                            completed_tasks += 1
                elif session.task and session.task.duration <= 25:
                    completed_tasks += 1
        
        if completed_tasks > 0:
            print(f"   • Tasks that will be completed: {completed_tasks}")

def save_schedule_to_file(schedule: Schedule, filename: str = "schedule.json") -> None:
    """Save schedule to JSON file."""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(schedule.to_dict(), f, indent=2, ensure_ascii=False)
        
        print(f"\n✅ Schedule saved to '{filename}'")
        print(f"💡 Use 'todoist_planner show_schedule' to view it later.")
        
    except IOError as e:
        print(f"Error saving schedule: {e}")
        raise