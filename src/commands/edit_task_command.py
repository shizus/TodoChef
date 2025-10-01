"""Command to edit tasks in local tasks.json file."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional


def load_tasks_file(file_path: str) -> Dict[str, Any]:
    """Load tasks from JSON file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Tasks file not found: {file_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_tasks_file(data: Dict[str, Any], file_path: str) -> None:
    """Save tasks to JSON file."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def find_task_by_id(tasks: List[Dict[str, Any]], task_id: str) -> Optional[Dict[str, Any]]:
    """Find a task by its ID."""
    for task in tasks:
        if task.get('id') == task_id:
            return task
    return None


def update_task_fields(task: Dict[str, Any], updates: Dict[str, Any]) -> None:
    """Update task fields and set modified_at timestamp."""
    # Apply updates
    for field, value in updates.items():
        if field == 'priority':
            task['priority'] = int(value)
        elif field == 'due_date':
            task['due_date'] = value
        elif field == 'duration':
            # Handle duration update - convert to v2 format if needed
            if isinstance(value, int):
                task['duration'] = {"amount": value, "unit": "minute"}
            else:
                task['duration'] = value
        elif field == 'content':
            task['content'] = value
        elif field == 'description':
            task['description'] = value
        else:
            task[field] = value
    
    # Update modified_at timestamp
    task['modified_at'] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def edit_tasks(task_ids: List[str], updates: Dict[str, Any], file_path: str = "tasks.json") -> None:
    """
    Edit multiple tasks in the local tasks.json file.
    
    Args:
        task_ids: List of task IDs to edit
        updates: Dictionary of field updates to apply
        file_path: Path to the tasks.json file
    """
    try:
        # Load tasks file
        data = load_tasks_file(file_path)
        tasks = data.get('tasks', [])
        
        updated_count = 0
        not_found = []
        
        # Process each task ID
        for task_id in task_ids:
            task = find_task_by_id(tasks, task_id)
            if task:
                update_task_fields(task, updates)
                updated_count += 1
                print(f"✅ Updated task {task_id}: {task.get('content', 'Unknown')}")
            else:
                not_found.append(task_id)
                print(f"❌ Task not found: {task_id}")
        
        # Save updated data
        if updated_count > 0:
            save_tasks_file(data, file_path)
            print(f"\\n🎉 Successfully updated {updated_count} task(s)")
        
        if not_found:
            print(f"\\n⚠️  {len(not_found)} task(s) not found: {', '.join(not_found)}")
            
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
    except json.JSONDecodeError as e:
        print(f"❌ Error reading JSON file: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


def execute_edit_task_command(args) -> None:
    """Execute the edit_task command."""
    task_ids = args.task_ids
    file_path = getattr(args, 'file', 'tasks.json')
    
    # Build updates dictionary from command line arguments
    updates = {}
    
    if hasattr(args, 'priority') and args.priority is not None:
        updates['priority'] = args.priority
    
    if hasattr(args, 'due_date') and args.due_date is not None:
        updates['due_date'] = args.due_date
    
    if hasattr(args, 'duration') and args.duration is not None:
        updates['duration'] = args.duration
    
    if hasattr(args, 'content') and args.content is not None:
        updates['content'] = args.content
    
    if hasattr(args, 'description') and args.description is not None:
        updates['description'] = args.description
    
    if not updates:
        print("❌ No updates specified. Use --priority, --due-date, --duration, --content, or --description")
        return
    
    print(f"🔄 Editing {len(task_ids)} task(s) with updates: {updates}")
    edit_tasks(task_ids, updates, file_path)