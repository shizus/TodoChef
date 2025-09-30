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
        try:
            # Use Todoist's native filtering instead of manual filtering
            filter_string = "(today | overdue) & (assigned to: me | unassigned)"
            
            response = requests.get(
                f"{self.base_url}/tasks",
                headers=self.headers,
                params={'filter': filter_string}
            )
            response.raise_for_status()
            tasks = response.json()
            
            # Sort tasks according to configuration
            return sort_tasks_by_config(tasks)
            
        except requests.RequestException as e:
            raise TodoistAPIError(f"Failed to fetch filtered tasks from Todoist: {e}")
    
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
        """Get the current user's ID using config.json cache or by querying tasks added by me."""
        if self._current_user_id is None:
            # First, try to load from config.json
            config = load_config()
            cached_user_id = config.get('user_id')
            
            if cached_user_id:
                self._current_user_id = cached_user_id
                return self._current_user_id
            
            # If not in config, get user ID from any task added by me
            try:
                response = requests.get(
                    f"{self.base_url}/tasks",
                    headers=self.headers,
                    params={'filter': 'added by: me', 'limit': 1}
                )
                response.raise_for_status()
                tasks = response.json()
                
                if tasks and len(tasks) > 0:
                    user_id = tasks[0].get('creator_id')
                    if user_id:
                        # Save the user ID to config.json for future use
                        config['user_id'] = user_id
                        save_config(config)
                        self._current_user_id = user_id
                        print(f"User ID detected and cached: {user_id}")
                        return self._current_user_id
                
                print("Warning: No tasks found to determine user ID")
                return None
                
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