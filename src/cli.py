"""Command-line interface for todoist planner using the core API."""

import argparse
import sys
from typing import List, Optional
from datetime import datetime
from .core.api import TodoistPlannerAPI
from .types import Task, Schedule
from .utils.date_utils import format_time


class CLI:
    """Command-line interface wrapper."""
    
    def __init__(self):
        self.api = TodoistPlannerAPI()
    
    def format_task_list(self, tasks: List[Task], show_assignment_note: bool = False) -> None:
        """Format and display task list."""
        if not tasks:
            print("No tasks due today or overdue.")
            return
        
        print(f"\nFound {len(tasks)} task(s) due today or overdue (sorted by priority, due date, duration):\n")
        print("-" * 80)
        
        for i, task in enumerate(tasks, 1):
            # Display task
            priority_indicator = "🔴" if task.priority == 4 else "🟡" if task.priority == 3 else "🟢" if task.priority == 2 else "⚪"
            print(f"{i:2d}. {priority_indicator} {task.content}")
            if task.description:
                print(f"    📝 {task.description}")
            print(f"    📁 {task.project_name}")
            if task.due_date:
                print(f"    📅 Due: {task.due_date}")
            if task.labels:
                print(f"    🏷️  Labels: {', '.join(task.labels)}")
            print()
        
        print("-" * 80)
        print(f"Total: {len(tasks)} task(s)")
        
        if show_assignment_note:
            print("\n💡 Note: Only showing tasks assigned to you or unassigned tasks.")
    
    def format_schedule(self, schedule: Schedule) -> None:
        """Format and display schedule."""
        print("📅 Generated Pomodoro Schedule:")
        print("=" * 80)
        
        work_sessions = 0
        
        for i, session in enumerate(schedule.sessions, 1):
            if session.session_type == 'work':
                work_sessions += 1
                icon = "🍅"
                if hasattr(session, 'tasks_in_pomodoro') and session.tasks_in_pomodoro:
                    # Multiple tasks in this pomodoro
                    task_descriptions = []
                    for task_info in session.tasks_in_pomodoro:
                        task = task_info['task']
                        time_spent = task_info['time']
                        if time_spent >= task.duration:
                            task_descriptions.append(f"{task.content} ✅")
                        else:
                            task_descriptions.append(f"{task.content} ({time_spent}/{task.duration}min)")
                    task_info = f" - {' → '.join(task_descriptions)}"
                elif session.task:
                    # Single task (fallback for existing sessions)
                    task_content = session.task.content
                    task_duration = session.task.duration
                    if task_duration <= 25:
                        task_info = f" - {task_content} ✅"
                    else:
                        task_info = f" - {task_content} (25/{task_duration}min)"
                else:
                    task_info = ""
            elif session.session_type == 'short_rest':
                icon = "☕"
                task_info = " - Short Break"
            else:  # long_rest
                icon = "🛌"
                task_info = " - Long Break"
            
            print(f"{i:2d}. {icon} {format_time(session.start_time)} - {format_time(session.end_time)}{task_info}")
        
        print("=" * 80)
        print(f"📊 Summary:")
        print(f"   • Total sessions: {len(schedule.sessions)}")
        print(f"   • Work sessions: {schedule.total_work_sessions}")
        print(f"   • Tasks to complete: {schedule.total_tasks}")
        
        if schedule.sessions:
            total_time = (
                datetime.combine(datetime.today(), schedule.sessions[-1].end_time) -
                datetime.combine(datetime.today(), schedule.sessions[0].start_time)
            )
            print(f"   • Total time: {total_time}")
            
            # Count completed tasks from the schedule
            completed_tasks = 0
            for session in schedule.sessions:
                if session.session_type == 'work':
                    if hasattr(session, 'tasks_in_pomodoro') and session.tasks_in_pomodoro:
                        for task_info in session.tasks_in_pomodoro:
                            if task_info['time'] >= task_info['task'].duration:
                                completed_tasks += 1
                    elif session.task and session.task.duration <= 25:
                        completed_tasks += 1
            
            if completed_tasks > 0:
                print(f"   • Tasks that will be completed: {completed_tasks}")
    
    def cmd_list(self, args) -> None:
        """Execute the list command."""
        try:
            if args.cached:
                print(f"Loading cached tasks from '{args.output}'...")
                tasks = self.api.load_cached_tasks(args.output)
                if not tasks:
                    print(f"No cached tasks found in '{args.output}'. Run without --cached to fetch from Todoist first.")
                    return
            else:
                print("Fetching tasks from Todoist...")
                tasks = self.api.get_todays_tasks(save_to_file=args.save, filename=args.output)
            
            self.format_task_list(tasks, show_assignment_note=not args.cached)
            
            if args.save and not args.cached:
                print(f"✅ Tasks saved to '{args.output}'")
                print(f"💡 Tip: You can edit the 'duration' field for each task to customize planning.")
                
        except Exception as e:
            print(f"Error: {e}")
            raise
    
    def cmd_plan(self, args) -> None:
        """Execute the plan command."""
        try:
            print(f"🍅 Planning Pomodoro schedule...")
            
            # Load tasks
            tasks = self.api.load_cached_tasks()
            if not tasks:
                print("No tasks found. Please run 'todoist_planner list --save' first.")
                return
            
            print(f"📋 Tasks to schedule: {len(tasks)}")
            
            # Get config for display
            config = self.api.config.pomodoro
            if config:
                task_duration = args.task_duration or config.task_duration
                pomodoro_work = args.pomodoro_work or config.pomodoro_work
                short_rest = args.short_rest or config.short_rest
                long_rest = args.long_rest or config.long_rest
            else:
                task_duration = args.task_duration or 15
                pomodoro_work = args.pomodoro_work or 25
                short_rest = args.short_rest or 5
                long_rest = args.long_rest or 15
            
            print(f"⏱️  Default task duration: {task_duration} minutes")
            print(f"🍅 Pomodoro work period: {pomodoro_work} minutes")
            print(f"☕ Short rest: {short_rest} minutes")
            print(f"🛌 Long rest: {long_rest} minutes")
            
            # Generate schedule
            schedule = self.api.generate_schedule(
                tasks=tasks,
                start_time_str=args.start_time,
                pomodoro_work=args.pomodoro_work,
                short_rest=args.short_rest,
                long_rest=args.long_rest
            )
            
            if args.start_time:
                from .utils.date_utils import parse_time_string
                start_time = parse_time_string(args.start_time)
                print(f"🕐 Starting at: {format_time(start_time)}")
            print()
            
            # Display schedule
            self.format_schedule(schedule)
            
            # Save schedule
            self.api.save_schedule(schedule)
            print(f"\n✅ Schedule saved to 'schedule.json'")
            print(f"💡 Use 'todoist_planner show_schedule' to view it later.")
            
        except Exception as e:
            print(f"Error generating plan: {e}")
            raise
    
    def cmd_show_schedule(self, args) -> None:
        """Execute the show_schedule command."""
        try:
            # For now, just indicate that this feature needs implementation
            print("📅 Show schedule functionality is not yet fully implemented in the refactored version.")
            print("💡 Please use 'todoist_planner plan' to generate and display a new schedule.")
            
        except Exception as e:
            print(f"Error showing schedule: {e}")
            raise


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
        cli = CLI()
        if args.command == 'list':
            cli.cmd_list(args)
        elif args.command == 'plan':
            cli.cmd_plan(args)
        elif args.command == 'show_schedule':
            cli.cmd_show_schedule(args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()