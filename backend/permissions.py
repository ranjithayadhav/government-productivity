
from fastapi import HTTPException

ADMIN = "Central Administrator"
HEAD = "Department Head"
LEAD = "Team Lead"
EMPLOYEE = "Employee"


def get_task_scope(user):

    role = user["role"]

    if role == ADMIN:
        return "1 = 1", ()

    elif role == HEAD:
        return (
            "users.department_id = %s",
            (user["department_id"],)
        )

    elif role == LEAD:
        return (
            "users.team_id = %s",
            (user["team_id"],)
        )

    elif role == EMPLOYEE:
        return (
            "tasks.assigned_to = %s",
            (user["id"],)
        )

    raise HTTPException(
        status_code=403,
        detail="Access denied"
    )


def get_department_scope(user):

    if user["role"] == ADMIN:
        return "1 = 1", ()

    if user["role"] in (HEAD, LEAD, EMPLOYEE):
        return (
            "departments.id = %s",
            (user["department_id"],)
        )

    raise HTTPException(
        status_code=403,
        detail="Access denied"
    )
