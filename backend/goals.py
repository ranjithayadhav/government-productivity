
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from auth import get_current_user, require_roles
from permissions import ADMIN, HEAD, LEAD, EMPLOYEE
from activity import log_activity

router = APIRouter(tags=["Goal Management"])


# Request validation model

class GoalCreate(BaseModel):

    title: str = Field(min_length=3, max_length=255)
    description: str = Field(
        min_length=1,
        max_length=2000
    )
    target_value: int = Field(gt=0)
    start_date: date
    deadline: date


# 1. View goals

@router.get("/goals")
def get_goals(user=Depends(get_current_user)):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT
            goals.id,
            goals.title,
            goals.description,
            goals.target_value,
            goals.current_value,
            goals.department_id,
            departments.name AS department_name,
            goals.created_by,
            users.name AS created_by_name,
            goals.start_date,
            goals.deadline,
            goals.status
        FROM goals
        JOIN departments
            ON goals.department_id = departments.id
        LEFT JOIN users
            ON goals.created_by = users.id
    """

    params = ()

    try:

        if user["role"] == ADMIN:
            pass

        elif user["role"] in (HEAD, LEAD):

            query += " WHERE goals.department_id = %s"
            params = (user["department_id"],)

        elif user["role"] == EMPLOYEE:

            query += """
                WHERE EXISTS (
                    SELECT 1
                    FROM tasks
                    WHERE tasks.goal_id = goals.id
                    AND tasks.assigned_to = %s
                )
                AND goals.department_id = %s
            """

            params = (
                user["id"],
                user["department_id"]
            )

        else:
            raise HTTPException(403, "Access denied")

        query += " ORDER BY goals.id DESC"

        cursor.execute(query, params)

        goals = cursor.fetchall()

        for goal in goals:

            target = goal["target_value"] or 0
            current = goal["current_value"] or 0

            goal["completion_percentage"] = (
                round(current / target * 100, 2)
                if target > 0 else 0
            )

        return goals

    finally:
        cursor.close()
        conn.close()


# 2. Create a goal

@router.post("/goals", status_code=201)
def create_goal(
    data: GoalCreate,
    user=Depends(require_roles(HEAD))
):

    if user["department_id"] is None:
        raise HTTPException(
            400,
            "Department is not configured"
        )

    if data.deadline < data.start_date:
        raise HTTPException(
            400,
            "Deadline cannot be before start date"
        )

    title = data.title.strip()
    description = data.description.strip()

    if len(title) < 3 or not description:
        raise HTTPException(
            400,
            "Invalid title or description"
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO goals (
                title,
                description,
                target_value,
                current_value,
                department_id,
                created_by,
                start_date,
                deadline,
                status
            )
            VALUES (
                %s, %s, %s, 0, %s,
                %s, %s, %s, 'Active'
            )
            """,
            (
                title,
                description,
                data.target_value,
                user["department_id"],
                user["id"],
                data.start_date,
                data.deadline
            )
        )

        goal_id = cursor.lastrowid

        log_activity(
            cursor,
            user["id"],
            "Goal Created",
            f"Created goal {goal_id}: {title}"
        )

        conn.commit()

        return {
            "message": "Goal created successfully",
            "goal_id": goal_id,
            "title": title,
            "department_id": user["department_id"],
            "created_by": user["id"],
            "status": "Active"
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()
