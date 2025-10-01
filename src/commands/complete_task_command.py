"""Command to mark tasks as complete in Todoist and local storage."""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from ..core.api import TodoistPlannerAPI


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


def complete_tasks(task_ids: List[str], file_path: str = "tasks.json") -> None:
    """
    Mark multiple tasks as complete in Todoist and local storage.
    
    Args:
        task_ids: List of task IDs to complete
        file_path: Path to the tasks.json file
    """
    api = TodoistPlannerAPI()
    
    try:
        # Load local tasks file
        data = load_tasks_file(file_path)
        tasks = data.get('tasks', [])
        
        completed_count = 0
        not_found = []
        api_errors = []
        
        # Process each task ID
        for task_id in task_ids:
            local_task = find_task_by_id(tasks, task_id)
            
            if not local_task:
                not_found.append(task_id)
                print(f"❌ Task not found locally: {task_id}")
                continue
            
            try:
                # Mark as complete in Todoist API
                # Note: We need to add a complete_task method to the API
                success = api.complete_task(task_id)
                
                if success:
                    # Update local task
                    local_task['is_completed'] = True
                    completed_count += 1
                    print(f"✅ Completed task {task_id}: {local_task.get('content', 'Unknown')}")
                else:
                    api_errors.append(task_id)
                    print(f"❌ Failed to complete task in Todoist: {task_id}")
                    
            except Exception as e:
                api_errors.append(task_id)
                print(f"❌ Error completing task {task_id}: {e}")
        
        # Save updated data if any tasks were completed
        if completed_count > 0:
            save_tasks_file(data, file_path)
            print(f"\\n🎉 Successfully completed {completed_count} task(s)")
        
        if not_found:
            print(f"\\n⚠️  {len(not_found)} task(s) not found locally: {', '.join(not_found)}")
        
        if api_errors:
            print(f"\\n⚠️  {len(api_errors)} task(s) failed to complete in Todoist: {', '.join(api_errors)}")
            
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
    except json.JSONDecodeError as e:
        print(f"❌ Error reading JSON file: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


def execute_complete_task_command(args) -> None:
    """Execute the complete_task command."""
    task_ids = args.task_ids
    file_path = getattr(args, 'file', 'tasks.json')
    
    print(f"🔄 Marking {len(task_ids)} task(s) as complete...")
    complete_tasks(task_ids, file_path)