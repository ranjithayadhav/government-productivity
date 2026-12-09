from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from database import get_connection
from auth import get_current_user
from permissions import get_task_scope, ADMIN, HEAD, EMPLOYEE

from ai.predict import predict_delay
from ai.kpi import calculate_kpi
from ai.recommendations import analyze_bottlenecks


router = APIRouter(
    prefix="/ai",
    tags=["Artificial Intelligence"]
)


def fetch_data(query, params=()):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(query, params)
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


# 1. ML DELAY PREDICTION

def calculate_predictions(user):
    condition, params = get_task_scope(user)

    query = f"""
        SELECT
            tasks.id,
            tasks.title,
            tasks.target_value,
            tasks.completed_value,
            tasks.deadline,
            tasks.complexity,
            tasks.documents_available,
            tasks.approval_pending,
            users.name AS assigned_to,

            (
                SELECT COUNT(*)
                FROM tasks AS t
                WHERE t.assigned_to = tasks.assigned_to
                AND t.status IN ('Pending', 'In Progress')
            ) AS pending_tasks

        FROM tasks
        JOIN users ON tasks.assigned_to = users.id
        WHERE {condition}
        ORDER BY tasks.id
    """

    tasks = fetch_data(query, params)

    predictions = []

    for task in tasks:

        target = task["target_value"]
        completed = task["completed_value"]

        result = {
            "task_id": task["id"],
            "title": task["title"],
            "assigned_to": task["assigned_to"]
        }

        if (
            target is None
            or target <= 0
            or completed is None
            or completed < 0
            or completed > target
        ):
            result.update({
                "prediction": "Invalid task data",
                "delay_probability": None,
                "risk_level": "Needs review"
            })

        elif completed == target:

            result.update({
                "prediction": "Completed",
                "delay_probability": None,
                "risk_level": "Not applicable"
            })

        elif any(
            task[field] is None
            for field in [
                "deadline",
                "complexity",
                "documents_available",
                "approval_pending"
            ]
        ):
            result.update({
                "prediction": "Insufficient input data",
                "delay_probability": None,
                "risk_level": "Needs review"
            })

        else:

            progress = completed / target * 100

            days_remaining = (
                task["deadline"] - date.today()
            ).days

            result.update(
                predict_delay(
                    progress=progress,
                    days_remaining=days_remaining,
                    pending_tasks=task["pending_tasks"],
                    complexity=task["complexity"],
                    documents_available=task[
                        "documents_available"
                    ],
                    approval_pending=task[
                        "approval_pending"
                    ]
                )
            )

        predictions.append(result)

    return {
        "total_tasks": len(predictions),
        "predictions": predictions
    }


# 2. KPI ANALYSIS

@router.get("/kpi")
def get_kpi(user=Depends(get_current_user)):
    if user["role"] == ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Use the department productivity report"
        ) 
    condition, params = get_task_scope(user)

    query = f"""
        SELECT
            tasks.target_value AS target,
            tasks.completed_value AS completed
        FROM tasks
        JOIN users ON tasks.assigned_to = users.id
        WHERE {condition}
    """

    tasks = fetch_data(query, params)

    return calculate_kpi(tasks)


# 3. SMART RECOMMENDATIONS

def calculate_recommendations(user):

    condition, params = get_task_scope(user)

    query = f"""
        SELECT remarks.remark
        FROM remarks
        JOIN tasks ON remarks.task_id = tasks.id
        JOIN users ON tasks.assigned_to = users.id
        WHERE {condition}
        ORDER BY remarks.id
    """

    rows = fetch_data(query, params)

    remarks = [
        row["remark"]
        for row in rows
        if row["remark"]
    ]

    return analyze_bottlenecks(remarks)
# 4. OVERALL TEAM AI ANALYSIS

@router.get("/team-summary")
def get_team_summary(user=Depends(get_current_user)):

    if user["role"] != HEAD:
        raise HTTPException(
            status_code=403,
            detail="Only Department Heads can access this report"
        )

    kpi = get_kpi(user)
    prediction_data = calculate_predictions(user)
    recommendation_data = calculate_recommendations(user)

    predictions = prediction_data.get("predictions", [])

    return {
        "total_tasks": kpi.get("total_tasks", 0),
        "completed_tasks": kpi.get("completed_tasks", 0),
        "pending_tasks": kpi.get("pending_tasks", 0),
        "overall_progress": kpi.get("overall_progress", 0),

        "high_risk": sum(
            p["risk_level"] == "High" for p in predictions
        ),

        "medium_risk": sum(
            p["risk_level"] == "Medium" for p in predictions
        ),

        "low_risk": sum(
            p["risk_level"] == "Low" for p in predictions
        ),

        "needs_review": sum(
            p["risk_level"] == "Needs review" for p in predictions
        ),

        "major_bottleneck": recommendation_data.get(
            "major_bottleneck", "Not available"
        )
    }
@router.get("/predictions")
def get_predictions(user=Depends(get_current_user)):

    if user["role"] in (ADMIN, HEAD):
        raise HTTPException(
            status_code=403,
            detail="Individual predictions are not available for this role"
        )

    return calculate_predictions(user)


@router.get("/recommendations")
def get_recommendations(user=Depends(get_current_user)):

    if user["role"] != EMPLOYEE:
        raise HTTPException(
            status_code=403,
            detail="Individual recommendations are restricted to employees"
        )

    return calculate_recommendations(user)