"""Show schedule command implementation."""

import json
import os
from datetime import datetime, time
from typing import Optional
from ..utils.date_utils import format_time

def execute(args) -> None:
    """Execute the show_schedule command."""
    try:
        schedule_data = load_schedule_from_file()
        if not schedule_data:
            print("No schedule found. Please run 'todoist_planner plan' first.")
            return
        
        display_schedule_from_data(schedule_data)
        
    except Exception as e:
        print(f"Error displaying schedule: {e}")
        raise

def load_schedule_from_file(filename: str = "schedule.json") -> dict:
    """Load schedule from JSON file."""
    if not os.path.exists(filename):
        return {}
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error reading schedule file: {e}")
        return {}

def display_schedule_from_data(schedule_data: dict) -> None:
    """Display schedule from loaded data."""
    sessions = schedule_data.get('sessions', [])
    created_at = schedule_data.get('created_at', 'Unknown')
    total_work_sessions = schedule_data.get('total_work_sessions', 0)
    total_tasks = schedule_data.get('total_tasks', 0)
    
    if not sessions:
        print("No sessions found in schedule.")
        return
    
    # Parse creation time
    try:
        created_dt = datetime.fromisoformat(created_at)
        created_str = created_dt.strftime("%Y-%m-%d %H:%M")
    except:
        created_str = created_at
    
    print(f"📅 Pomodoro Schedule (Created: {created_str})")
    print("=" * 80)
    
    current_date = None
    for i, session_data in enumerate(sessions, 1):
        start_time_str = session_data.get('start_time', '')
        end_time_str = session_data.get('end_time', '')
        session_type = session_data.get('session_type', 'unknown')
        task_content = session_data.get('task_content', '')
        
        # Determine icon and description
        if session_type == 'work':
            icon = "🍅"
            description = f" - {task_content}" if task_content else " - Work Session"
        elif session_type == 'short_rest':
            icon = "☕"
            description = " - Short Break"
        elif session_type == 'long_rest':
            icon = "🛌"
            description = " - Long Break"
        else:
            icon = "❓"
            description = f" - {session_type}"
        
        # Display session
        print(f"{i:2d}. {icon} {start_time_str} - {end_time_str}{description}")
    
    print("=" * 80)
    print(f"📊 Schedule Summary:")
    print(f"   • Total sessions: {len(sessions)}")
    print(f"   • Work sessions: {total_work_sessions}")
    print(f"   • Tasks planned: {total_tasks}")
    
    # Calculate current status
    current_time = datetime.now().time()
    current_session = find_current_session(sessions, current_time)
    
    if current_session:
        session_num = current_session['index']
        session_data = current_session['session']
        session_type = session_data.get('session_type', 'unknown')
        
        if session_type == 'work':
            status_icon = "🍅"
            status_text = "Working"
            task_content = session_data.get('task_content', '')
            if task_content:
                status_text += f" on: {task_content}"
        elif session_type == 'short_rest':
            status_icon = "☕"
            status_text = "Short break"
        elif session_type == 'long_rest':
            status_icon = "🛌"
            status_text = "Long break"
        else:
            status_icon = "❓"
            status_text = "Unknown session"
        
        print(f"\n🕐 Current Status: {status_icon} {status_text} (Session #{session_num})")
        print(f"   Ends at: {session_data.get('end_time', 'Unknown')}")
    else:
        # Check if we're before the schedule starts or after it ends
        if sessions:
            first_start = sessions[0].get('start_time', '')
            last_end = sessions[-1].get('end_time', '')
            
            try:
                first_start_time = time.fromisoformat(first_start)
                last_end_time = time.fromisoformat(last_end)
                
                if current_time < first_start_time:
                    print(f"\n⏰ Schedule starts at {first_start}")
                elif current_time > last_end_time:
                    print(f"\n✅ Schedule completed! (Ended at {last_end})")
                else:
                    print(f"\n❓ Current time doesn't match any session")
            except:
                print(f"\n❓ Unable to determine current status")

def find_current_session(sessions: list, current_time: time) -> Optional[dict]:
    """Find the session that should be active at the current time."""
    for i, session in enumerate(sessions):
        try:
            start_time = time.fromisoformat(session.get('start_time', ''))
            end_time = time.fromisoformat(session.get('end_time', ''))
            
            if start_time <= current_time <= end_time:
                return {'index': i + 1, 'session': session}
        except:
            continue
    
    return None