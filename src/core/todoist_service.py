"""Core Todoist service for API interactions."""

import os
import requests
from typing import List, Dict, Any, Optional, Protocol
from datetime import datetime, date


class TodoistAPIError(Exception):
    """Custom exception for Todoist API errors."""
    pass


class TodoistClientProtocol(Protocol):
    """Protocol for Todoist client implementations."""
    
    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks from Todoist."""
        ...
    
    def get_projects(self) -> List[Dict[str, Any]]:
        """Get all projects from Todoist."""
        ...
    
    def add_task(self, content: str, project_id: Optional[str] = None) -> Dict[str, Any]:
        """Add a new task to Todoist."""
        ...
    
    def delete_task(self, task_id: str) -> bool:
        """Delete a task from Todoist."""
        ...


class TodoistAPIClient:
    """Real Todoist API client implementation."""
    
    def __init__(self, api_token: Optional[str] = None):
        self.api_token = api_token or os.getenv('TODOIST_API_TOKEN')
        if not self.api_token:
            raise TodoistAPIError("Todoist API token not found. Please set TODOIST_API_TOKEN environment variable.")
        
        self.base_url = "https://api.todoist.com/rest/v2"
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }
        self._projects_cache = None
    
    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks from Todoist API."""
        try:
            response = requests.get(f"{self.base_url}/tasks", headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TodoistAPIError(f"Failed to fetch tasks: {e}")
    
    def get_projects(self) -> List[Dict[str, Any]]:
        """Get all projects from Todoist API with caching."""
        if self._projects_cache is None:
            try:
                response = requests.get(f"{self.base_url}/projects", headers=self.headers)
                response.raise_for_status()
                self._projects_cache = response.json()
            except requests.RequestException as e:
                raise TodoistAPIError(f"Failed to fetch projects: {e}")
        
        return self._projects_cache
    
    def add_task(self, content: str, project_id: Optional[str] = None) -> Dict[str, Any]:
        """Add a new task to Todoist."""
        data = {"content": content}
        if project_id:
            data["project_id"] = project_id
        
        try:
            response = requests.post(f"{self.base_url}/tasks", headers=self.headers, json=data)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TodoistAPIError(f"Failed to add task: {e}")
    
    def delete_task(self, task_id: str) -> bool:
        """Delete a task from Todoist."""
        try:
            response = requests.delete(f"{self.base_url}/tasks/{task_id}", headers=self.headers)
            response.raise_for_status()
            return True
        except requests.RequestException as e:
            raise TodoistAPIError(f"Failed to delete task: {e}")


class TodoistService:
    """Core service for Todoist operations."""
    
    def __init__(self, client: TodoistClientProtocol):
        self.client = client
        self._projects_map = None
    
    @property
    def projects_map(self) -> Dict[str, str]:
        """Get a mapping of project IDs to project names."""
        if self._projects_map is None:
            projects = self.client.get_projects()
            self._projects_map = {project['id']: project['name'] for project in projects}
        return self._projects_map
    
    def get_project_name(self, project_id: str) -> str:
        """Get project name by ID."""
        return self.projects_map.get(project_id, 'Unknown')
    
    def get_current_user_id(self, config_manager) -> str:
        """Get current user ID, using config cache or API detection."""
        # Check if we have cached user ID
        if config_manager.config.user_id:
            return config_manager.config.user_id
        
        # Detect user ID by creating and deleting a temporary task
        try:
            temp_task = self.client.add_task("__temp_task_for_user_detection__")
            user_id = temp_task.get('creator_id')
            
            if user_id:
                # Clean up the temporary task
                self.client.delete_task(temp_task['id'])
                # Save user ID to config
                config_manager.update_user_id(user_id)
                return user_id
            else:
                raise TodoistAPIError("Could not determine user ID from API response")
                
        except Exception as e:
            raise TodoistAPIError(f"Failed to detect user ID: {e}")
    
    def get_todays_and_overdue_tasks(self, config_manager, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get tasks due today or overdue, filtered by assignment."""
        if user_id is None:
            user_id = self.get_current_user_id(config_manager)
        
        all_tasks = self.client.get_all_tasks()
        today = date.today()
        
        filtered_tasks = []
        for task in all_tasks:
            # Filter by assignment: include if assigned to me or unassigned
            assignee_id = task.get('assignee_id')
            if assignee_id is not None and assignee_id != user_id:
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
                            # Add project name to task data
                            task_with_project = task.copy()
                            task_with_project['project_name'] = self.get_project_name(task.get('project_id', ''))
                            task_with_project['due_date'] = due_date_str
                            task_with_project['duration'] = 15  # Default duration
                            filtered_tasks.append(task_with_project)
                    except (ValueError, AttributeError):
                        # Skip tasks with invalid dates
                        continue
        
        return config_manager.sort_tasks_by_config(filtered_tasks)