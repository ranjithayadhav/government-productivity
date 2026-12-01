

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pathlib import Path
# import mysql.connector

from database import get_connection
from ai.nlp import analyze_remark

app = FastAPI(title="Government Productivity Intelligence System")
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/ui",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend"
)




@app.get("/")
def home():
    return {
        "message": "Government Productivity System is running"
    }


@app.get("/tasks")
def get_tasks():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            tasks.id,
            tasks.title,
            tasks.target_value,
            tasks.completed_value,
            tasks.status,
            users.name AS assigned_to
        FROM tasks
        JOIN users ON tasks.assigned_to = users.id
    """)

    tasks = cursor.fetchall()

    cursor.close()
    connection.close()

    return tasks
@app.get("/dashboard")
def get_dashboard():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            COUNT(*) AS total_tasks,
            SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_tasks,
            SUM(CASE WHEN status != 'Completed' THEN 1 ELSE 0 END) AS pending_tasks,
            SUM(target_value) AS total_target,
            SUM(completed_value) AS total_completed
        FROM tasks
    """)

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    total_target = result["total_target"] or 0
    total_completed = result["total_completed"] or 0

    if total_target > 0:
        completion_percentage = round(
            (total_completed / total_target) * 100, 2
        )
    else:
        completion_percentage = 0

    return {
        "total_tasks": result["total_tasks"],
        "completed_tasks": result["completed_tasks"],
        "pending_tasks": result["pending_tasks"],
        "total_target": total_target,
        "total_completed": total_completed,
        "completion_percentage": completion_percentage
    }
@app.post("/analyze-remark")
def analyze_employee_remark(data: dict):

    text = data.get("remark", "")

    result = analyze_remark(text)

    return {
        "remark": text,
        "analysis": result
    }
@app.get("/ai-insights")
def get_ai_insights():

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            tasks.title,
            tasks.target_value,
            tasks.completed_value,
            tasks.status,
            users.name AS assigned_to
        FROM tasks
        JOIN users ON tasks.assigned_to = users.id
    """)

    tasks = cursor.fetchall()

    cursor.close()
    connection.close()

    insights = []

    for task in tasks:

        target = task["target_value"]
        completed = task["completed_value"]

        if target > 0:
            completion = (completed / target) * 100
        else:
            completion = 0

        if completion < 75:

            insights.append({
                "type": "warning",
                "task": task["title"],
                "message": (
                    f"{task['title']} has reached only "
                    f"{round(completion, 1)}% completion."
                ),
                "assigned_to": task["assigned_to"]
            })

        elif completion >= 100:

            insights.append({
                "type": "success",
                "task": task["title"],
                "message": (
                    f"{task['title']} has been completed successfully."
                ),
                "assigned_to": task["assigned_to"]
            })

        else:

            insights.append({
                "type": "info",
                "task": task["title"],
                "message": (
                    f"{task['title']} is progressing at "
                    f"{round(completion, 1)}% completion."
                ),
                "assigned_to": task["assigned_to"]
            })

    return {
        "insights": insights
    }