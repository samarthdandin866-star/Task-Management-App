# Task Management App — DayPlan

**Introduction:** DayPlan is a local task manager with CRUD operations, three statuses, priority levels, due dates, searching and filters. It tracks completed and overdue tasks in a dashboard and saves data in SQLite.

**Problem:** Students and workers often lose track of deadlines when tasks are scattered across notes.

**Architecture:** Browser UI → Python backend → SQLite tasks table. Forms validate input and redirect after changes.

**Main algorithm:** The task status controls whether a record is considered completed. Completion rate = completed tasks ÷ total tasks × 100. Overdue tasks are non-completed tasks with a due date before today.

**Demo:** Add a high-priority task, edit it, mark complete, filter completed tasks, reopen it and delete it.

**Viva questions**
- What is CRUD? Create, Read, Update and Delete.
- How is filtering implemented? SQL WHERE conditions are added based on search text, status and priority.
- How is completion rate calculated? Completed count divided by total count multiplied by 100.
- How do you identify overdue tasks? Check incomplete tasks whose due date is before today.
- Does data persist? Yes, SQLite stores all task records in a local database file.
- Future scope? Authentication, recurring tasks, reminders and shared projects.
