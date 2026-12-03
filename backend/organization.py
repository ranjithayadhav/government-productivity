
from fastapi import APIRouter, Depends, HTTPException

from database import get_connection
from auth import get_current_user
from permissions import ADMIN, HEAD, LEAD, EMPLOYEE

router = APIRouter(tags=["Organization"])


def fetch_rows(query, params=()):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(query, params)
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


# 1. View departments

@router.get("/departments")
def get_departments(user=Depends(get_current_user)):

    query = """
        SELECT id, name
        FROM departments
    """

    if user["role"] == ADMIN:
        return fetch_rows(query + " ORDER BY id")

    if user["role"] in (HEAD, LEAD, EMPLOYEE):
        return fetch_rows(
            query + " WHERE id = %s",
            (user["department_id"],)
        )

    raise HTTPException(403, "Access denied")


# 2. View teams

@router.get("/teams")
def get_teams(user=Depends(get_current_user)):

    query = """
        SELECT
            teams.id,
            teams.name,
            teams.department_id,
            departments.name AS department_name,
            teams.team_lead_id,
            users.name AS team_lead_name
        FROM teams
        JOIN departments
            ON teams.department_id = departments.id
        LEFT JOIN users
            ON teams.team_lead_id = users.id
    """

    if user["role"] == ADMIN:
        return fetch_rows(query + " ORDER BY teams.id")

    if user["role"] == HEAD:
        return fetch_rows(
            query + " WHERE teams.department_id = %s",
            (user["department_id"],)
        )

    if user["role"] in (LEAD, EMPLOYEE):
        return fetch_rows(
            query + """
                WHERE teams.id = %s
                AND teams.department_id = %s
            """,
            (user["team_id"], user["department_id"])
        )

    raise HTTPException(403, "Access denied")


# 3. View employees

@router.get("/employees")
def get_employees(user=Depends(get_current_user)):

    query = """
        SELECT
            users.id,
            users.name,
            users.email,
            users.role,
            users.department_id,
            users.team_id,
            departments.name AS department_name,
            teams.name AS team_name
        FROM users
        LEFT JOIN departments
            ON users.department_id = departments.id
        LEFT JOIN teams
            ON users.team_id = teams.id
        WHERE users.is_active = 1
        AND users.role = 'Employee'
    """

    if user["role"] == ADMIN:
        return fetch_rows(query + " ORDER BY users.id")

    if user["role"] == HEAD:
        return fetch_rows(
            query + " AND users.department_id = %s",
            (user["department_id"],)
        )

    if user["role"] == LEAD:
        return fetch_rows(
            query + """
                AND users.team_id = %s
                AND users.department_id = %s
            """,
            (user["team_id"], user["department_id"])
        )

    if user["role"] == EMPLOYEE:
        return fetch_rows(
            query + " AND users.id = %s",
            (user["id"],)
        )

    raise HTTPException(403, "Access denied")
