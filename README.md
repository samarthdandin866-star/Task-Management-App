# DayPlan — Task Management App

## Problem and objective
Organize daily activities by task status, priority and deadline so unfinished and overdue work is easy to identify.

## Features
- Create, edit, complete/reopen and delete individual tasks.
- Status: Pending, In progress, Completed.
- Priority: Low, Medium, High.
- Optional due date and description.
- Search by title or description; filter by status/priority.
- Dashboard shows totals, pending, completed, overdue and percentage completion.
- Data persists in SQLite after the browser is closed.

## Setup
Run `python server.py` or double-click `run.bat`. Open **http://127.0.0.1:8003**. Requires Python 3.10+ only.

## Architecture
HTML forms → Python validation → SQLite INSERT, SELECT, UPDATE and DELETE. The tasks table stores title, description, priority, status, due_date, created and updated. The backend sorts unfinished items, due dates and priorities. Completion rate is completed divided by total times 100. Overdue means incomplete with a date before today.

## Demonstration
1. Create a task named Submit assignment, priority High and tomorrow's due date.
2. Edit its title or set it In progress.
3. Filter by High priority, then mark the task complete.
4. Open Completed and verify the record. Reopen it and show it returns to Pending.
5. Delete the task after confirming the action and review dashboard counters.

## Tests
Run `python -m unittest test_app -v`. Four integration tests cover initial sample data, CRUD, status toggling, filters and validation.

## Limitations
Local single-user prototype. Future work could include accounts, reminders, recurring tasks, calendar integration and shared projects.
