# Todoist Planner Runner Script (PowerShell)
# This script uses Poetry to manage dependencies and run the application

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

# Check if Poetry is installed
if (-not (Get-Command poetry -ErrorAction SilentlyContinue)) {
    Write-Host "Poetry is not installed. Please install Poetry first:"
    Write-Host "Install-Script -Name poetry"
    Write-Host "# or visit: https://python-poetry.org/docs/#installation"
    exit 1
}

# Install dependencies if needed (Poetry handles virtual env automatically)
if (-not (Test-Path "poetry.lock")) {
    Write-Host "Installing dependencies with Poetry..."
    poetry install
} else {
    # Check if environment exists and install if needed
    $envInfo = poetry env info --path 2>$null
    if (-not $envInfo) {
        Write-Host "Installing dependencies with Poetry..."
        poetry install
    }
}

# Show Python version being used
Write-Host "Using Python version:"
poetry run python --version

# Run the application with all passed arguments
poetry run python main.py $args