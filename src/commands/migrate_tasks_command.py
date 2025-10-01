"""Command to migrate tasks.json from v1 to v2 schema."""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List


def migrate_tasks_file(input_file: str = "tasks.json", backup_suffix: str = ".bak") -> None:
    """
    Migrate tasks.json from v1 to v2 schema.
    
    Args:
        input_file: Path to the tasks.json file
        backup_suffix: Suffix for backup file
    """
    input_path = Path(input_file)
    
    if not input_path.exists():
        print(f"❌ File {input_file} not found.")
        return
    
    # Create backup
    backup_path = input_path.with_suffix(input_path.suffix + backup_suffix)
    shutil.copy2(input_path, backup_path)
    print(f"✅ Created backup: {backup_path}")
    
    # Load existing data
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ Error reading JSON file: {e}")
        return
    
    # Convert tasks to v2 schema
    if "tasks" in data and isinstance(data["tasks"], list):
        migrated_tasks = []
        
        for task in data["tasks"]:
            migrated_task = migrate_single_task(task)
            migrated_tasks.append(migrated_task)
        
        data["tasks"] = migrated_tasks
        
        # Update metadata
        data["schema_version"] = "v2"
        data["migrated_at"] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        
        # Save migrated data
        with open(input_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Successfully migrated {len(migrated_tasks)} tasks to v2 schema")
        print(f"📁 Updated file: {input_path}")
        
    else:
        print("❌ Invalid tasks.json format - 'tasks' array not found")


def migrate_single_task(task: Dict[str, Any]) -> Dict[str, Any]:
    """
    Migrate a single task from v1 to v2 schema.
    
    Args:
        task: Task dictionary in v1 format
        
    Returns:
        Task dictionary in v2 format
    """
    migrated_task = task.copy()
    
    # Convert duration from int to object
    if "duration" in migrated_task:
        duration_value = migrated_task["duration"]
        if isinstance(duration_value, int):
            migrated_task["duration"] = {
                "amount": duration_value,
                "unit": "minute"
            }
    else:
        migrated_task["duration"] = {
            "amount": 15,
            "unit": "minute"
        }
    
    # Handle created_at
    if "created_at" not in migrated_task or not migrated_task["created_at"]:
        migrated_task["created_at"] = None
    
    # Add new v2 fields
    migrated_task["modified_at"] = None
    migrated_task["is_completed"] = False
    
    return migrated_task


def execute_migrate_tasks_command(args) -> None:
    """Execute the migrate_tasks command."""
    file_path = getattr(args, 'file', 'tasks.json')
    
    print("🔄 Starting migration to v2 schema...")
    migrate_tasks_file(file_path)
    print("✨ Migration completed!")