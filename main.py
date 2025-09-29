#!/usr/bin/env python3
"""
Todoist Planner - A command-line application to manage and schedule tasks from Todoist.
"""

import argparse
import sys
from src.commands import list_command, plan_command, show_schedule_command

def main():
    """Main entry point for the todoist_planner CLI."""
    parser = argparse.ArgumentParser(
        description="Todoist Planner - Manage and schedule your Todoist tasks",
        prog="todoist_planner"
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List today\'s and overdue tasks')
    list_parser.add_argument('--save', action='store_true', help='Save tasks to JSON file')
    list_parser.add_argument('-o', '--output', default='tasks.json', help='Output file path (default: tasks.json)')
    list_parser.add_argument('--overwrite', action='store_true', help='Overwrite existing file without prompting')
    list_parser.add_argument('--cached', action='store_true', help='Load tasks from cached file instead of fetching from Todoist')
    
    # Plan command
    plan_parser = subparsers.add_parser('plan', help='Generate Pomodoro schedule for tasks')
    plan_parser.add_argument('--task_duration', type=int, help='Default task duration in minutes')
    plan_parser.add_argument('--pomodoro_work', type=int, help='Pomodoro work period in minutes')
    plan_parser.add_argument('--short_rest', type=int, help='Short rest duration in minutes')
    plan_parser.add_argument('--long_rest', type=int, help='Long rest duration in minutes')
    plan_parser.add_argument('--start_time', help='Starting time for scheduling (HH:MM format)')
    
    # Show schedule command
    show_parser = subparsers.add_parser('show_schedule', help='Display the current schedule')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'list':
            list_command.execute(args)
        elif args.command == 'plan':
            plan_command.execute(args)
        elif args.command == 'show_schedule':
            show_schedule_command.execute(args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()