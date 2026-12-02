
from fastapi import APIRouter, Depends

from database import get_connection
from auth import require_roles
from permissions import ADMIN

router = APIRouter(tags=["Activity Logs"])


def log_activity(cursor, user_id, action, details=""):

    cursor.execute(
        """
        INSERT INTO activity_logs
            (user_id, action, details)
        VALUES (%s, %s, %s)
        """,
        (user_id, action, details)
    )


@router.get("/activity-logs")
def get_activity_logs(
    user=Depends(require_roles(ADMIN))
):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                activity_logs.id,
                activity_logs.user_id,
                users.name AS user_name,
                activity_logs.action,
                activity_logs.details,
                activity_logs.created_at
            FROM activity_logs
            LEFT JOIN users
                ON activity_logs.user_id = users.id
            ORDER BY activity_logs.id DESC
            LIMIT 100
            """
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()
