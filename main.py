
from flask import Flask, render_template, request, redirect
import sqlite3

app = Flask(__name__)

# Database connection
def get_db():
    conn = sqlite3.connect("tasks.db")
    conn.row_factory = sqlite3.Row
    return conn

# Create and upgrade database safely
with get_db() as conn:

    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task TEXT NOT NULL,
            completed INTEGER DEFAULT 0
        )
    """)

    columns = [
        row["name"]
        for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
    ]

    if "priority" not in columns:
        conn.execute(
            "ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'Medium'"
        )

    if "due_date" not in columns:
        conn.execute(
            "ALTER TABLE tasks ADD COLUMN due_date TEXT"
        )

# Home page
@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        task = request.form.get("task")
        priority = request.form.get("priority", "Medium")
        due_date = request.form.get("due_date") or None

        if task and task.strip():

            if priority not in ["High", "Medium", "Low"]:
                priority = "Medium"

            with get_db() as conn:
                conn.execute("""
                    INSERT INTO tasks (task, priority, due_date)
                    VALUES (?, ?, ?)
                """, (task.strip(), priority, due_date))

        return redirect("/")

    with get_db() as conn:

        tasks = conn.execute(
            "SELECT * FROM tasks ORDER BY id DESC"
        ).fetchall()

    total = len(tasks)

    completed = sum(
        task["completed"] for task in tasks
    )

    progress = int(
        (completed / total) * 100
    ) if total else 0

    return render_template(
        "index.html",
        tasks=tasks,
        total=total,
        completed=completed,
        progress=progress
    )

# Complete task
@app.route("/complete/<int:task_id>")
def complete(task_id):

    with get_db() as conn:

        conn.execute(
            "UPDATE tasks SET completed = 1 WHERE id = ?",
            (task_id,)
        )

    return redirect("/")

# Delete task
@app.route("/delete/<int:task_id>")
def delete(task_id):

    with get_db() as conn:

        conn.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

    return redirect("/")

# Edit task
@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit(task_id):

    with get_db() as conn:

        task = conn.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if task is None:
            return redirect("/")

        if request.method == "POST":

            new_task = request.form.get("task")
            priority = request.form.get("priority", "Medium")
            due_date = request.form.get("due_date") or None

            if not new_task or not new_task.strip():
                return "Task name cannot be empty", 400

            if priority not in ["High", "Medium", "Low"]:
                priority = "Medium"

            conn.execute("""
                UPDATE tasks
                SET task = ?, priority = ?, due_date = ?
                WHERE id = ?
            """, (
                new_task.strip(),
                priority,
                due_date,
                task_id
            ))

            return redirect("/")

    return render_template("edit.html", task=task)

if __name__ == "__main__":
    app.run(debug=True)