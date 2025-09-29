@echo off
REM Todoist Planner Runner Script (Batch)
REM This script uses Poetry to run the Todoist planner

cd /d "%~dp0"

REM Check if Poetry is installed
poetry --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Poetry is not installed. Please install Poetry first:
    echo https://python-poetry.org/docs/#installation
    exit /b 1
)

REM Install dependencies if needed
if not exist "poetry.lock" (
    echo Installing dependencies with Poetry...
    poetry install
)

REM Run the application using Poetry
poetry run python main.py %*