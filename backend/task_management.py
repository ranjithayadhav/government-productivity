
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database import get_connection
from auth import require_roles
from permissions import HEAD, LEAD, EMPLOYEE
from activity import log_activity
from ai.nlp import analyze_remark
from goal_sync import sync_goal_progress

router = APIRouter(tags=["Task Management"])


# ==========================================
# REQUEST MODELS
# ==========================================

class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=1, max_length=2000)
    target_value: int = Field(gt=0, le=2147483647)
    assigned_to: int = Field(gt=0)
    goal_id: int = Field(gt=0)
    priority: Literal["Low", "Medium", "High"] = "Medium"
    start_date: date
    deadline: date

    complexity: int | None = Field(
        default=None, ge=1, le=5
    )

    documents_available: Literal[0, 1] | None = None

    approval_pending: Literal[0, 1] | None = None

class ProgressUpdate(BaseModel):
    completed_value: int = Field(ge=0)


class RemarkCreate(BaseModel):
    remark: str = Field(min_length=1, max_length=2000)


# ==========================================
# 1. TEAM LEAD ASSIGNS A TASK
# ==========================================
@router.post("/tasks", status_code=201)
def create_task(
    data: TaskCreate,
    user=Depends(require_roles(HEAD))
):

    if user["department_id"] is None:
        raise HTTPException(400, "Department is not configured")

    if data.deadline < data.start_date:
        raise HTTPException(400, "Invalid task dates")

    title = data.title.strip()
    description = data.description.strip()

    if len(title) < 3 or not description:
        raise HTTPException(400, "Invalid task details")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

                # 1. Verify Team Lead belongs to the same department

        cursor.execute(
            """
            SELECT users.id, users.name
            FROM users
            JOIN teams ON teams.id = users.team_id
            WHERE users.id = %s
            AND users.department_id = %s
            AND teams.department_id = users.department_id
            AND teams.team_lead_id = users.id
            AND users.role = 'Team Lead'
            AND users.is_active = 1
            """,
            (
                data.assigned_to,
                user["department_id"]
            )
        )

        employee = cursor.fetchone()

        if not employee:
            raise HTTPException(
                403,
                "Team Lead is not in your department"
            )

        # 2. Verify goal belongs to the same department

        cursor.execute(
            """
            SELECT id, start_date, deadline
            FROM goals
            WHERE id = %s
            AND department_id = %s
            AND status = 'Active'
            """,
            (
                data.goal_id,
                user["department_id"]
            )
        )

        goal = cursor.fetchone()

        if not goal:
            raise HTTPException(
                404,
                "Active department goal not found"
            )

        if goal["start_date"] and data.start_date < goal["start_date"]:
            raise HTTPException(
                400,
                "Task starts before the goal"
            )

        if goal["deadline"] and data.deadline > goal["deadline"]:
            raise HTTPException(
                400,
                "Task deadline exceeds goal deadline"
            )

        # 3. Insert new task with ML input fields

        cursor.execute(
            """
            INSERT INTO tasks (
                title,
                description,
                target_value,
                completed_value,
                status,
                assigned_to,
                goal_id,
                assigned_by,
                priority,
                start_date,
                deadline,
                complexity,
                documents_available,
                approval_pending
            )
            VALUES (
                %s, %s, %s, 0,
                'Pending', %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s
            )
            """,
            (
                title,
                description,
                data.target_value,
                data.assigned_to,
                data.goal_id,
                user["id"],
                data.priority,
                data.start_date,
                data.deadline,
                data.complexity,
                data.documents_available,
                data.approval_pending
            )
        )

        task_id = cursor.lastrowid

        # 4. Record activity

        log_activity(
            cursor,
            user["id"],
            "Task Assigned",
            f"Task {task_id} assigned to {employee['name']}"
        )

        # 5. Save changes

        conn.commit()

        return {
            "message": "Task assigned successfully",
            "task_id": task_id,
            "title": title,
            "assigned_to": employee["name"],
            "status": "Pending"
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

# ==========================================
# 2. EMPLOYEE UPDATES TASK PROGRESS
# ==========================================

@router.patch("/tasks/{task_id}/progress")
def update_progress(
    task_id: int,
    data: ProgressUpdate,
    user=Depends(require_roles(EMPLOYEE))
):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Find the goal associated with the employee's task

        cursor.execute(
            """
            SELECT goal_id
            FROM tasks
            WHERE id = %s AND assigned_to = %s
            """,
            (task_id, user["id"])
        )

        task_reference = cursor.fetchone()

        if not task_reference:
            raise HTTPException(
                404,
                "Assigned task not found"
            )

        goal_id = task_reference["goal_id"]

        # Lock the goal before updating its tasks

        cursor.execute(
            """
            SELECT id
            FROM goals
            WHERE id = %s
            FOR UPDATE
            """,
            (goal_id,)
        )

        if not cursor.fetchone():
            raise HTTPException(404, "Goal not found")

        # Verify and lock the assigned task

        cursor.execute(
            """
            SELECT
                id,
                title,
                target_value,
                completed_value,
                goal_id
            FROM tasks
            WHERE id = %s
            AND assigned_to = %s
            AND goal_id = %s
            FOR UPDATE
            """,
            (task_id, user["id"], goal_id)
        )

        task = cursor.fetchone()

        if not task:
            raise HTTPException(
                404,
                "Assigned task not found"
            )

        target = task["target_value"]

        # Validate target and completed value

        if target is None or target <= 0:
            raise HTTPException(
                400,
                "Task has an invalid target"
            )

        if data.completed_value > target:
            raise HTTPException(
                400,
                "Completed value cannot exceed target"
            )

        # Automatically determine task status

        if data.completed_value == target:
            status = "Completed"

        elif data.completed_value == 0:
            status = "Pending"

        else:
            status = "In Progress"

        # Update task progress

        cursor.execute(
            """
            UPDATE tasks
            SET completed_value = %s,
                status = %s
            WHERE id = %s
            AND assigned_to = %s
            """,
            (
                data.completed_value,
                status,
                task_id,
                user["id"]
            )
        )

        # Calculate task completion percentage

        percentage = round(
            data.completed_value / target * 100,
            2
        )

        # Record activity

        log_activity(
            cursor,
            user["id"],
            "Progress Updated",
            f"Task {task_id}: {percentage}% completed"
        )

        # NEW: Automatically synchronize goal progress

        goal_progress = sync_goal_progress(
            cursor,
            task["goal_id"]
        )

        # Save task, goal and activity updates together

        conn.commit()

        return {
            "message": "Progress updated successfully",
            "task_id": task_id,
            "target_value": target,
            "completed_value": data.completed_value,
            "completion_percentage": percentage,
            "status": status,
            "goal_progress": goal_progress
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# ==========================================
# 3. EMPLOYEE SUBMITS REMARKS
# ==========================================

@router.post("/tasks/{task_id}/remarks", status_code=201)
def submit_remark(
    task_id: int,
    data: RemarkCreate,
    user=Depends(require_roles(EMPLOYEE))
):

    remark = data.remark.strip()

    if not remark:
        raise HTTPException(
            400,
            "Remark cannot be empty"
        )

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Verify employee owns the task

        cursor.execute(
            """
            SELECT id
            FROM tasks
            WHERE id = %s
            AND assigned_to = %s
            FOR UPDATE
            """,
            (task_id, user["id"])
        )

        if not cursor.fetchone():
            raise HTTPException(
                404,
                "Assigned task not found"
            )

        # Analyze remark using NLP engine

        analysis = analyze_remark(remark)

        sentiment = None
        category = None

        if isinstance(analysis, dict):

            if analysis.get("sentiment") is not None:
                sentiment = str(
                    analysis["sentiment"]
                )[:50]

            if analysis.get("category") is not None:
                category = str(
                    analysis["category"]
                )[:100]

        # Save remark and NLP analysis

        cursor.execute(
            """
            INSERT INTO remarks (
                task_id,
                remark,
                user_id,
                sentiment,
                category
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                task_id,
                remark,
                user["id"],
                sentiment,
                category
            )
        )

        remark_id = cursor.lastrowid

        # Record activity

        log_activity(
            cursor,
            user["id"],
            "Remark Submitted",
            f"Remark {remark_id} submitted for task {task_id}"
        )

        conn.commit()

        return {
            "message": "Remark submitted successfully",
            "remark_id": remark_id,
            "task_id": task_id,
            "remark": remark,
            "analysis": analysis
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()
# ==========================================
# 4. TEAM LEAD UPDATES ML INPUTS
# ==========================================

class MLInputUpdate(BaseModel):

    complexity: int = Field(ge=1, le=5)

    documents_available: Literal[0, 1]

    approval_pending: Literal[0, 1]


@router.patch("/tasks/{task_id}/ml-inputs")
def update_ml_inputs(
    task_id: int,
    data: MLInputUpdate,
    user=Depends(require_roles(LEAD))
):

    if user["team_id"] is None or user["department_id"] is None:
        raise HTTPException(400, "Team is not configured")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Verify task belongs to the Team Lead's team

        cursor.execute(
            """
            SELECT tasks.id, tasks.title
            FROM tasks
            JOIN users ON tasks.assigned_to = users.id
            WHERE tasks.id = %s
            AND users.team_id = %s
            AND users.department_id = %s
            AND users.role = 'Employee'
            FOR UPDATE
            """,
            (
                task_id,
                user["team_id"],
                user["department_id"]
            )
        )

        task = cursor.fetchone()

        if not task:
            raise HTTPException(
                404,
                "Task not found in your team"
            )

        # Update ML input values

        cursor.execute(
            """
            UPDATE tasks
            SET complexity = %s,
                documents_available = %s,
                approval_pending = %s
            WHERE id = %s
            """,
            (
                data.complexity,
                data.documents_available,
                data.approval_pending,
                task_id
            )
        )

        # Record activity

        log_activity(
            cursor,
            user["id"],
            "ML Inputs Updated",
            f"ML input values updated for task {task_id}"
        )

        conn.commit()

        return {
            "message": "ML inputs updated successfully",
            "task_id": task_id,
            "title": task["title"],
            "complexity": data.complexity,
            "documents_available": data.documents_available,
            "approval_pending": data.approval_pending
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()
        # ==========================================
# 5. TEAM LEAD ALLOCATES EXISTING TASK
# ==========================================

class TaskAllocation(BaseModel):
    assigned_to: int = Field(gt=0)


@router.patch("/tasks/{task_id}/allocate")
def allocate_task(
    task_id: int,
    data: TaskAllocation,
    user=Depends(require_roles(LEAD))
):

    if user["team_id"] is None or user["department_id"] is None:
        raise HTTPException(400, "Team is not configured")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT id, title, status
            FROM tasks
            WHERE id = %s
            AND assigned_to = %s
            AND status = 'Pending'
            AND completed_value = 0
            FOR UPDATE
            """,
            (task_id, user["id"])
        )

        task = cursor.fetchone()

        if not task:
            raise HTTPException(
                404,
                "Pending task assigned to you was not found"
            )

        cursor.execute(
            """
            SELECT id, name
            FROM users
            WHERE id = %s
            AND team_id = %s
            AND department_id = %s
            AND role = 'Employee'
            AND is_active = 1
            """,
            (
                data.assigned_to,
                user["team_id"],
                user["department_id"]
            )
        )

        employee = cursor.fetchone()

        if not employee:
            raise HTTPException(
                403,
                "Employee does not belong to your team"
            )

        cursor.execute(
            """
            UPDATE tasks
            SET assigned_to = %s
            WHERE id = %s
            """,
            (data.assigned_to, task_id)
        )

        log_activity(
            cursor,
            user["id"],
            "Task Allocated",
            f"Task {task_id} allocated to {employee['name']}"
        )

        conn.commit()

        return {
            "message": "Task allocated successfully",
            "task_id": task_id,
            "assigned_to": employee["name"]
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()