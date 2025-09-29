# Todoist Planner

A command-line application to manage and schedule tasks from Todoist using the Pomodoro Technique.

## Features

- **List Tasks**: Fetch today's and overdue tasks from Todoist (assigned to you or unassigned)
- **Save Tasks**: Export tasks to JSON with customizable durations
- **Pomodoro Planning**: Generate intelligent schedules using the Pomodoro Technique
- **Schedule Display**: View your current Pomodoro schedule with real-time status
- **Configuration**: Customizable defaults for task durations and Pomodoro settings
- **Smart Filtering**: Automatically filters tasks by assignment (shows only your tasks and unassigned tasks)

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd todoist_planner
```

2. Create and activate a virtual environment:
```bash
python -m venv venv

# On Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# On Windows (Command Prompt)
venv\Scripts\activate.bat

# On macOS/Linux
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up your Todoist API token:
   - Get your API token from [Todoist Integrations](https://todoist.com/prefs/integrations)
   - The `.env` file already exists in the project root
   - Update it with your token: `TODOIST_API_TOKEN=your_token_here`

## Usage

### List Today's Tasks

List all incomplete tasks due today or overdue (includes tasks assigned to you or unassigned tasks):

```bash
python main.py list
# OR (using the runner script)
.\run.ps1 list
```

Save tasks to a JSON file:

```bash
python main.py list --save
python main.py list --save -o my_tasks.json
python main.py list --save --overwrite
# OR (using the runner script)
.\run.ps1 list --save
```

### Plan Your Day

Generate a Pomodoro schedule for your tasks:

```bash
python main.py plan
# OR (using the runner script)
.\run.ps1 plan
```

Customize Pomodoro settings:

```bash
python main.py plan --task_duration 30 --pomodoro_work 25 --short_rest 5 --long_rest 15
python main.py plan --start_time 09:00
# OR (using the runner script)
.\run.ps1 plan --task_duration 30 --start_time 09:00
```

### View Your Schedule

Display your current Pomodoro schedule:

```bash
python main.py show_schedule
# OR (using the runner script)
.\run.ps1 show_schedule
```

## Configuration

The application uses a `config.json` file to store default settings. If it doesn't exist, it will be created automatically with these defaults:

```json
{
  "task_duration": 15,
  "pomodoro_work": 25,
  "short_rest": 5,
  "long_rest": 15
}
```

## Project Structure

```
todoist_planner/
├── src/
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── list_command.py
│   │   ├── plan_command.py
│   │   └── show_schedule_command.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── todoist_service.py
│   ├── types/
│   │   └── __init__.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── date_utils.py
│   └── __init__.py
├── venv/                      # Virtual environment (created after setup)
├── .env                       # Your Todoist API token
├── main.py                    # Main application entry point
├── run.ps1                    # PowerShell runner script
├── run.bat                    # Batch runner script
├── requirements.txt           # Python dependencies
├── requirements-dev.txt       # Development dependencies
├── package.json              # Project metadata
├── README.md                  # This file
├── config.json               # Default configuration (auto-created)
├── tasks.json                # Saved tasks (created by --save)
└── schedule.json              # Generated schedule (created by plan)

## Task Assignment Filtering

The application automatically filters tasks to show only:
- **Tasks assigned to you** (where `assignee_id` matches your user ID)
- **Unassigned tasks** (where `assignee_id` is `null`)

This means you won't see tasks that are assigned to other people in shared projects, helping you focus on your own responsibilities.

## Customizing Task Durations

After saving tasks with `todoist_planner list --save`, you can edit the `tasks.json` file to customize individual task durations:

```json
{
  "tasks": [
    {
      "id": "123456789",
      "content": "Write project proposal",
      "duration": 45,
      ...
    }
  ]
}
```

## Command Reference

### `list`
- `--save`: Save tasks to JSON file
- `-o, --output <file>`: Specify output file (default: tasks.json)
- `--overwrite`: Overwrite existing file without prompting

### `plan`
- `--task_duration <minutes>`: Default task duration (default: 15)
- `--pomodoro_work <minutes>`: Work period duration (default: 25)
- `--short_rest <minutes>`: Short break duration (default: 5)
- `--long_rest <minutes>`: Long break duration (default: 15)
- `--start_time <HH:MM>`: Starting time for schedule (default: current time)

### `show_schedule`
- No additional options

## Requirements

- Python 3.7+
- Todoist account with API access
- Internet connection

## License

MIT License - see LICENSE file for details.