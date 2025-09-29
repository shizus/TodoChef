@echo off
REM Todoist Planner Runner Script
REM This script activates the virtual environment and runs the Todoist planner

cd /d "%~dp0"

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the application with all passed arguments
venv\Scripts\python.exe main.py %*

REM Deactivate virtual environment
deactivate