"""Core Todoist service for API interactions."""

import os
import requests
from typing import List, Dict, Any, Optional, Protocol
from dotenv import load_dotenv


class TodoistAPIError(Exception):
    """Custom exception for Todoist API errors."""
    pass


class TodoistClientProtocol(Protocol):
    """Protocol for Todoist client implementations."""
    
    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks from Todoist."""
        ...
    
    def get_filtered_tasks(self, filter_string: str) -> List[Dict[str, Any]]:
        """Get tasks using Todoist's native filtering."""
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
    
    def complete_task(self, task_id: str) -> bool:
        """Mark a task as complete in Todoist."""
        ...


class TodoistAPIClient:
    """Real Todoist API client implementation."""
    
    def __init__(self, api_token: Optional[str] = None):
        # Load environment variables from .env file
        load_dotenv()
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
    
    def get_filtered_tasks(self, filter_string: str) -> List[Dict[str, Any]]:
        """Get tasks using Todoist's native filtering."""
        try:
            response = requests.get(
                f"{self.base_url}/tasks",
                headers=self.headers,
                params={'filter': filter_string}
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TodoistAPIError(f"Failed to fetch filtered tasks: {e}")
    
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
        
        # Detect user ID using 'added by: me' filter
        try:
            tasks = self.client.get_filtered_tasks('added by: me')
            
            if tasks and len(tasks) > 0:
                user_id = tasks[0].get('creator_id')
                if user_id:
                    # Save user ID to config
                    config_manager.update_user_id(user_id)
                    return user_id
            
            raise TodoistAPIError("No tasks found to determine user ID")
                
        except Exception as e:
            raise TodoistAPIError(f"Failed to detect user ID: {e}")
    
    def get_todays_and_overdue_tasks(self, config_manager, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get tasks due today or overdue, using Todoist's native filtering."""
        try:
            # Use Todoist's native filtering for efficiency
            # Include tasks assigned to me OR unassigned
            filter_string = "(today | overdue) & (assigned to: me | !assigned)"
            tasks = self.client.get_filtered_tasks(filter_string)
            
            # Enhance tasks with project names and default duration
            enhanced_tasks = []
            for task in tasks:
                task_with_project = task.copy()
                task_with_project['project_name'] = self.get_project_name(task.get('project_id', ''))
                
                # Add due_date for compatibility
                if task.get('due') and task['due'].get('date'):
                    task_with_project['due_date'] = task['due']['date']
                
                task_with_project['duration'] = 15  # Default duration
                enhanced_tasks.append(task_with_project)
            
            return config_manager.sort_tasks_by_config(enhanced_tasks)
            
        except Exception as e:
            raise TodoistAPIError(f"Failed to fetch today's and overdue tasks: {e}")