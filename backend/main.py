
from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from database import get_connection
from ai.nlp import analyze_remark
from auth import router as auth_router, get_current_user
from permissions import get_task_scope, ADMIN, HEAD, LEAD, EMPLOYEE
from organization import router as organization_router
from goals import router as goals_router
from activity import router as activity_router
from task_management import router as task_management_router
from ai_integration import router as ai_router
from fastapi import HTTPException
app = FastAPI(
    title="Government Productivity Intelligence System"
)

app.include_router(auth_router)
app.include_router(organization_router)
app.include_router(goals_router)
app.include_router(activity_router)
app.include_router(task_management_router)
app.include_router(ai_router)
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/ui",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend"
)


# Database query helper

def fetch_data(query, params=(), single=False):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(query, params)

        if single:
            return cursor.fetchone()

        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


# 1. Server health check

@app.get("/")
def home():
    return {
        "message": "Government Productivity System is running"
    }


# 2. Role-based task viewing

@app.get("/tasks")
def get_tasks(user=Depends(get_current_user)):

    condition, params = get_task_scope(user)

    query = f"""
        SELECT
            tasks.id,
            tasks.title,
            tasks.description,
            tasks.target_value,
            tasks.completed_value,
            tasks.status,
            tasks.priority,
            tasks.start_date,
            tasks.deadline,
            tasks.goal_id,
            tasks.complexity,
            tasks.documents_available,
            tasks.approval_pending,
            users.name AS assigned_to,
            users.id AS assigned_to_id
        FROM tasks
        JOIN users ON tasks.assigned_to = users.id
        WHERE {condition}
        ORDER BY tasks.id
    """

    return fetch_data(query, params)


# 3. Role-based dashboard

@app.get("/dashboard")
def dashboard(user=Depends(get_current_user)):

    condition, params = get_task_scope(user)

    query = f"""
        SELECT
            COUNT(*) AS total_tasks,

            COALESCE(SUM(
                CASE WHEN tasks.status = 'Completed'
                THEN 1 ELSE 0 END
            ), 0) AS completed_tasks,

            COALESCE(SUM(
                CASE WHEN tasks.status = 'Completed'
                THEN 0 ELSE 1 END
            ), 0) AS pending_tasks,

            COALESCE(SUM(tasks.target_value), 0)
                AS total_target,

            COALESCE(SUM(tasks.completed_value), 0)
                AS total_completed

        FROM tasks
        JOIN users ON tasks.assigned_to = users.id
        WHERE {condition}
    """

    result = fetch_data(query, params, single=True)

    total_target = int(result["total_target"])
    total_completed = int(result["total_completed"])

    if total_target > 0:
        percentage = round(
            total_completed / total_target * 100, 2
        )
    else:
        percentage = 0

    result["completion_percentage"] = percentage

    return result


# 4. Authenticated NLP remark analysis

@app.post("/analyze-remark")
def analyze(data: dict, user=Depends(get_current_user)):

    if user["role"] != EMPLOYEE:
        raise HTTPException(
            status_code=403,
            detail="Only employees can analyze remarks"
        )

    remark = data.get("remark", "")

    if not isinstance(remark, str):
        raise HTTPException(
            status_code=400,
            detail="Remark must be text"
        )

    remark = remark.strip()

    if not remark:
        raise HTTPException(
            status_code=400,
            detail="Remark cannot be empty"
        )

    if len(remark) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Remark is too long"
        )

    return {
        "remark": remark,
        "analysis": analyze_remark(remark)
    }


# 5. Role-based AI insights

@app.get("/ai-insights")
def ai_insights(user=Depends(get_current_user)):

    if user["role"] not in (LEAD, EMPLOYEE):
        raise HTTPException(
            status_code=403,
            detail="Individual AI insights are not available for this role"
        )

    condition, params = get_task_scope(user)

    query = f"""
        SELECT
            tasks.id,
            tasks.title,
            tasks.target_value,
            tasks.completed_value,
            tasks.status,
            users.name AS assigned_to
        FROM tasks
        JOIN users ON tasks.assigned_to = users.id
        WHERE {condition}
    """

    tasks = fetch_data(query, params)

    insights = []

    for task in tasks:

        target = task["target_value"] or 0
        completed = task["completed_value"] or 0

        percentage = (
            completed / target * 100
            if target > 0 else 0
        )

        if target <= 0:

            insight_type = "info"
            message = "No valid target has been configured."

        elif percentage >= 100:

            insight_type = "success"
            message = "Task target achieved successfully."

        elif percentage < 75:

            insight_type = "warning"
            message = (
                f"Task completion is {percentage:.1f}%. "
                "Progress requires monitoring."
            )

        else:

            insight_type = "info"
            message = (
                f"Task completion is {percentage:.1f}%. "
                "Task is progressing."
            )

        insights.append({
            "type": insight_type,
            "task": task["title"],
            "message": message,
            "assigned_to": task["assigned_to"]
        })

    return {"insights": insights}
