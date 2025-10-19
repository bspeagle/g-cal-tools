#!/usr/bin/env python3
"""
Google Calendar Tools - CLI Interface

A collection of utilities for Google Calendar operations.
"""

import sys
from datetime import datetime, timedelta
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich import print as rprint

from helpers.auth import get_calendar_service, verify_authentication, AuthenticationError
from helpers.calendar_service import CalendarService, CalendarServiceError
from helpers.event_cloner import EventCloner


console = Console()


def print_banner():
    """Display application banner"""
    banner = """
[bold cyan]╔═══════════════════════════════════════════╗[/bold cyan]
[bold cyan]║    Google Calendar Tools [white]🗓️[/white]               ║[/bold cyan]
[bold cyan]║    Your Calendar Utilities Swiss Army Knife  ║[/bold cyan]
[bold cyan]╚═══════════════════════════════════════════╝[/bold cyan]
"""
    console.print(banner)


def display_calendars(calendars):
    """Display calendars in a formatted table"""
    table = Table(title="📅 Available Calendars", show_header=True, header_style="bold magenta")
    table.add_column("#", style="cyan", width=4)
    table.add_column("Calendar Name", style="green")
    table.add_column("Access", style="yellow", width=12)
    table.add_column("Primary", justify="center", width=8)
    
    for idx, cal in enumerate(calendars, 1):
        primary = "✓" if cal.get('primary') else ""
        table.add_row(str(idx), cal['summary'], cal['access_role'], primary)
    
    console.print(table)


def select_calendar(calendars, prompt_text="Select calendar"):
    """Prompts user to select a calendar from the list"""
    while True:
        choice = Prompt.ask(f"{prompt_text} (1-{len(calendars)}, or 'c' to cancel)", default="c")
        if choice.lower() == 'c':
            return None
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(calendars):
                return calendars[idx]
            console.print("[red]Invalid selection. Please try again.[/red]")
        except ValueError:
            console.print("[red]Invalid input. Please enter a number.[/red]")


def get_date_range() -> tuple[Optional[str], Optional[str]]:
    """Prompts user for optional date range filtering"""
    if not Confirm.ask("Do you want to filter by date range?", default=False):
        return None, None
    
    console.print("\n[cyan]Enter dates in YYYY-MM-DD format[/cyan]")
    time_min = time_max = None
    
    while True:
        start_date_str = Prompt.ask("Start date (leave empty for no start limit)", default="")
        if not start_date_str:
            break
        try:
            time_min = datetime.strptime(start_date_str, "%Y-%m-%d").isoformat() + 'Z'
            break
        except ValueError:
            console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
    
    while True:
        end_date_str = Prompt.ask("End date (leave empty for no end limit)", default="")
        if not end_date_str:
            break
        try:
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            time_max = end_date.isoformat() + 'Z'
            break
        except ValueError:
            console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
    
    return time_min, time_max


def clone_calendar_events(calendar_service: CalendarService):
    """Main workflow for cloning events between calendars"""
    console.print("\n[bold cyan]═══ Clone Calendar Events ═══[/bold cyan]\n")
    
    try:
        # Get list of calendars
        with console.status("[bold green]Fetching calendars..."):
            calendars = calendar_service.list_calendars()
        
        if not calendars:
            console.print("[red]No calendars found![/red]")
            return
        
        # Select source calendar
        console.print("\n[bold]Step 1: Select SOURCE calendar[/bold]")
        display_calendars(calendars)
        source_cal = select_calendar(calendars, "Select source calendar")
        
        if not source_cal:
            console.print("[yellow]Operation cancelled.[/yellow]")
            return
        
        console.print(f"\n[green]✓[/green] Source: {source_cal['summary']}")
        
        # Select destination calendar
        console.print("\n[bold]Step 2: Select DESTINATION calendar[/bold]")
        display_calendars(calendars)
        dest_cal = select_calendar(calendars, "Select destination calendar")
        
        if not dest_cal:
            console.print("[yellow]Operation cancelled.[/yellow]")
            return
        
        if dest_cal['id'] == source_cal['id']:
            console.print("[red]Source and destination cannot be the same![/red]")
            return
        
        console.print(f"\n[green]✓[/green] Destination: {dest_cal['summary']}")
        
        # Get date range
        console.print("\n[bold]Step 3: Configure date range (optional)[/bold]")
        time_min, time_max = get_date_range()
        
        # Count events and check for duplicates
        event_cloner = EventCloner(calendar_service)
        with console.status("[bold green]Analyzing events..."):
            event_count = event_cloner.count_events_in_range(
                source_cal['id'], time_min, time_max
            )
        
        console.print(f"\n[cyan]Found {event_count} events to clone[/cyan]")
        
        if event_count == 0:
            console.print("[yellow]No events to clone. Exiting.[/yellow]")
            return
        
        # Configuration options
        console.print("\n[bold]Step 4: Clone options[/bold]")
        include_attendees = Confirm.ask("Include attendees?", default=True)
        include_reminders = Confirm.ask("Include reminders?", default=True)
        
        # Confirm operation
        console.print("\n[bold yellow]Summary:[/bold yellow]")
        console.print(f"  From: {source_cal['summary']}")
        console.print(f"  To: {dest_cal['summary']}")
        console.print(f"  Events: {event_count}")
        console.print(f"  Date range: {time_min or 'All'} to {time_max or 'All'}")
        console.print(f"  Include attendees: {'Yes' if include_attendees else 'No'}")
        console.print(f"  Include reminders: {'Yes' if include_reminders else 'No'}")
        
        if not Confirm.ask("\n[bold]Proceed with cloning?[/bold]", default=False):
            console.print("[yellow]Operation cancelled.[/yellow]")
            return
        
        # Perform cloning with progress bar
        console.print("\n[bold green]Cloning events...[/bold green]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Cloning events...", total=100)
            task_initialized = [False]  # Use list to modify in nested function
            
            def update_progress(completed, total):
                # First callback sets the actual total
                if not task_initialized[0]:
                    progress.update(task, total=total)
                    task_initialized[0] = True
                progress.update(task, completed=completed)
            
            results = event_cloner.clone_events(
                source_calendar_id=source_cal['id'],
                destination_calendar_id=dest_cal['id'],
                time_min=time_min,
                time_max=time_max,
                include_attendees=include_attendees,
                include_reminders=include_reminders,
                progress_callback=update_progress
            )
            
            # Ensure progress bar shows 100% when complete
            if task_initialized[0]:
                # Had events to clone, mark as complete
                progress.update(task, completed=progress.tasks[task].total)
            else:
                # No events were cloned (all duplicates/skipped)
                progress.update(task, completed=100, total=100)
        
        # Display results
        console.print("\n[bold cyan]═══ Cloning Results ═══[/bold cyan]")
        console.print(f"[green]✓ Successfully cloned:[/green] {results['cloned']}")
        console.print(f"[yellow]⊘ Skipped (duplicates/cancelled):[/yellow] {results['skipped']}")
        console.print(f"[red]✗ Failed:[/red] {results['failed']}")
        
        if results['errors']:
            console.print("\n[bold red]Errors:[/bold red]")
            for error in results['errors'][:10]:  # Show first 10 errors
                console.print(f"  • {error.get('event', 'Unknown')}: {error['error']}")
            if len(results['errors']) > 10:
                console.print(f"  ... and {len(results['errors']) - 10} more errors")
        
        console.print("\n[bold green]✓ Cloning complete![/bold green]")
        
    except CalendarServiceError as e:
        console.print(f"\n[red]Calendar service error: {e}[/red]")
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/red]")


def main_menu():
    """Display main menu and handle user selection"""
    while True:
        console.print("\n[bold cyan]Main Menu[/bold cyan]")
        console.print("1. Clone calendar events")
        console.print("2. Exit")
        
        choice = Prompt.ask("Select an option", choices=["1", "2"], default="1")
        
        if choice == "2":
            console.print("\n[cyan]Farewell! ⚓[/cyan]")
            sys.exit(0)
        
        return choice


def main():
    """Main application entry point"""
    try:
        print_banner()
        
        # Authenticate
        console.print("[bold]Authenticating...[/bold]")
        service = get_calendar_service()
        console.print("[green]✓ Authentication successful![/green]\n")
        
        calendar_service = CalendarService(service)
        
        while True:
            choice = main_menu()
            
            if choice == "1":
                clone_calendar_events(calendar_service)
            
            if not Confirm.ask("\nPerform another operation?", default=True):
                console.print("\n[cyan]Farewell! ⚓[/cyan]")
                break
    
    except AuthenticationError as e:
        console.print(f"\n[red]{e}[/red]")
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Operation interrupted by user.[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
