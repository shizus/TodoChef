"""List command implementation."""

import json
import os
from typing import List, Dict, Any
from ..services.todoist_service import TodoistService, TodoistAPIError
from ..types import Task
from ..utils.config import sort_tasks_by_config

def execute(args) -> None:
    """Execute the list command."""
    try:
        todoist = None
        
        if args.cached:
            # Load from cached file
            tasks_data = load_tasks_from_cache(args.output)
            if not tasks_data:
                print(f"No cached tasks found in '{args.output}'. Run without --cached to fetch from Todoist first.")
                return
            print(f"Loading cached tasks from '{args.output}'...")
        else:
            # Initialize Todoist service
            todoist = TodoistService()
            
            # Fetch today's and overdue tasks
            print("Fetching tasks from Todoist...")
            tasks_data = todoist.get_todays_and_overdue_tasks()
            
            if not tasks_data:
                print("No tasks due today or overdue.")
                return
        
        # Convert to Task objects and display
        tasks = []
        print(f"\nFound {len(tasks_data)} task(s) due today or overdue (sorted by priority, due date, duration):\n")
        print("-" * 80)
        
        for i, task_data in enumerate(tasks_data, 1):
            # Get project name
            if todoist:
                project_name = todoist.get_project_name(task_data.get('project_id', ''))
            else:
                # For cached data, project_name should already be in the data
                project_name = task_data.get('project_name', 'Unknown')
            
            # Create Task object
            task = Task.from_dict(task_data, project_name)
            tasks.append(task)
            
            # Display task
            priority_indicator = "🔴" if task.priority == 4 else "🟡" if task.priority == 3 else "🟢" if task.priority == 2 else "⚪"
            print(f"{i:2d}. {priority_indicator} {task.content}")
            if task.description:
                print(f"    📝 {task.description}")
            print(f"    📁 {task.project_name}")
            if task.due_date:
                print(f"    📅 Due: {task.due_date}")
            if task.labels:
                print(f"    🏷️  Labels: {', '.join(task.labels)}")
            print()
        
        print("-" * 80)
        print(f"Total: {len(tasks)} task(s)")
        
        # Save to file if requested
        if args.save:
            save_tasks_to_file(tasks, args.output, args.overwrite)
            
    except TodoistAPIError as e:
        print(f"Todoist API Error: {e}")
        raise
    except Exception as e:
        print(f"Unexpected error: {e}")
        raise

def save_tasks_to_file(tasks: List[Task], output_file: str, overwrite: bool) -> None:
    """Save tasks to JSON file."""
    if os.path.exists(output_file) and not overwrite:
        response = input(f"File '{output_file}' already exists. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("Operation cancelled.")
            return
    
    try:
        # Load existing tasks if file exists to preserve durations
        existing_tasks = {}
        if os.path.exists(output_file):
            try:
                with open(output_file, 'r', encoding='utf-8') as f:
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
            'created_at': json.dumps({"$date": {"$numberLong": str(int(__import__('time').time() * 1000))}}),
            'note': 'You can edit the duration field for individual tasks (in minutes)'
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(tasks_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Tasks saved to '{output_file}'")
        print(f"💡 Tip: You can edit the 'duration' field for each task to customize planning.")
        
    except IOError as e:
        print(f"Error saving file: {e}")
        raise

def load_tasks_from_cache(filename: str = "tasks.json") -> List[Dict[str, Any]]:
    """Load tasks from cached JSON file and apply sorting."""
    if not os.path.exists(filename):
        return []
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extract tasks from the data structure
        if isinstance(data, dict) and 'tasks' in data:
            tasks_data = data['tasks']
        elif isinstance(data, list):
            tasks_data = data
        else:
            return []
        
        # Apply the same sorting as the API call would
        return sort_tasks_by_config(tasks_data)
        
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error reading cached tasks file: {e}")
        return []