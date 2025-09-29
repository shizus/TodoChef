# Todoist Planner Runner Script (PowerShell)
# This script activates the virtual environment and runs the Todoist planner

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

# Activate virtual environment
& .\venv\Scripts\Activate.ps1

# Run the application with all passed arguments
& ".\venv\Scripts\python.exe" main.py $args

# Deactivate is automatic when script ends