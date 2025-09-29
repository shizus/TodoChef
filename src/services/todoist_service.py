"""Todoist API service for fetching tasks."""

import os
import requests
import time
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from ..utils.config import load_config, save_config, sort_tasks_by_config

class TodoistAPIError(Exception):
    """Custom exception for Todoist API errors."""
    pass

class TodoistService:
    """Service class for interacting with Todoist API."""
    
    def __init__(self):
        """Initialize the Todoist service with API token from .env file."""
        load_dotenv()
        self.api_token = os.getenv('TODOIST_API_TOKEN')
        if not self.api_token:
            raise TodoistAPIError("TODOIST_API_TOKEN not found in .env file")
        
        self.base_url = "https://api.todoist.com/rest/v2"
        self.headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
        }
        self._current_user_id = None
    
    def get_tasks(self) -> List[Dict[str, Any]]:
        """Fetch all active (incomplete) tasks from Todoist."""
        try:
            response = requests.get(
                f"{self.base_url}/tasks",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TodoistAPIError(f"Failed to fetch tasks from Todoist: {e}")
    
    def get_todays_and_overdue_tasks(self) -> List[Dict[str, Any]]:
        """Get tasks that are due today or overdue, filtered by assignment (assigned to me or unassigned)."""
        all_tasks = self.get_tasks()
        today = date.today()
        current_user_id = self.get_current_user_id()
        
        filtered_tasks = []
        for task in all_tasks:
            # Filter by assignment: include if assigned to me or unassigned
            assignee_id = task.get('assignee_id')
            if assignee_id is not None and assignee_id != current_user_id:
                # Task is assigned to someone else, skip it
                continue
            
            # Filter by due date
            if task.get('due'):
                due_date_str = task['due'].get('date')
                if due_date_str:
                    try:
                        # Parse date (could be YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)
                        if 'T' in due_date_str:
                            due_date = datetime.fromisoformat(due_date_str.replace('Z', '')).date()
                        else:
                            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
                        
                        # Include if due today or overdue
                        if due_date <= today:
                            filtered_tasks.append(task)
                    except ValueError:
                        # If we can't parse the date, skip this task
                        continue
        
        # Sort tasks according to configuration
        return sort_tasks_by_config(filtered_tasks)
    
    def get_projects(self) -> List[Dict[str, Any]]:
        """Fetch all projects from Todoist."""
        try:
            response = requests.get(
                f"{self.base_url}/projects",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TodoistAPIError(f"Failed to fetch projects from Todoist: {e}")
    
    def get_current_user_id(self) -> Optional[str]:
        """Get the current user's ID using config.json cache or by creating a temporary task."""
        if self._current_user_id is None:
            # First, try to load from config.json
            config = load_config()
            cached_user_id = config.get('user_id')
            
            if cached_user_id:
                self._current_user_id = cached_user_id
                return self._current_user_id
            
            # If not in config, determine user ID by creating a temporary task
            try:
                # Find the inbox project
                projects = self.get_projects()
                inbox_project = next((p for p in projects if p.get('is_inbox_project', False)), None)
                
                if not inbox_project:
                    # Fallback: use the first project or None
                    inbox_project = projects[0] if projects else None
                
                if inbox_project:
                    # Create a temporary task to get the creator_id
                    temp_task_data = {
                        'content': 'TEMP_TASK_FOR_USER_ID_DETECTION',
                        'project_id': inbox_project['id']
                    }
                    
                    print("Detecting user ID by creating temporary task...")
                    response = requests.post(
                        f"{self.base_url}/tasks",
                        json=temp_task_data,
                        headers=self.headers
                    )
                    response.raise_for_status()
                    temp_task = response.json()
                    
                    # Extract the user ID from creator_id
                    user_id = temp_task.get('creator_id')
                    
                    # Delete the temporary task immediately
                    if temp_task.get('id'):
                        try:
                            delete_response = requests.delete(
                                f"{self.base_url}/tasks/{temp_task['id']}",
                                headers=self.headers
                            )
                            delete_response.raise_for_status()
                            print("Temporary task cleaned up successfully.")
                        except requests.RequestException:
                            print(f"Warning: Could not delete temporary task {temp_task['id']}. You may need to delete it manually.")
                    
                    if user_id:
                        # Save the user ID to config.json for future use
                        config['user_id'] = user_id
                        save_config(config)
                        self._current_user_id = user_id
                        return self._current_user_id
                
                # Fallback: try to get from existing tasks
                tasks = self.get_tasks()
                if tasks:
                    user_id = tasks[0].get('creator_id')
                    if user_id:
                        config['user_id'] = user_id
                        save_config(config)
                        self._current_user_id = user_id
                        return self._current_user_id
                
            except Exception as e:
                print(f"Warning: Could not determine user ID: {e}")
                self._current_user_id = None
        
        return self._current_user_id
    
    def get_project_name(self, project_id: str) -> str:
        """Get project name by project ID."""
        try:
            projects = self.get_projects()
            for project in projects:
                if project['id'] == project_id:
                    return project['name']
            return "Unknown Project"
        except:
            return "Unknown Project"