
def sync_goal_progress(cursor, goal_id):

    cursor.execute(
        """
        SELECT id, target_value
        FROM goals
        WHERE id = %s
        FOR UPDATE
        """,
        (goal_id,)
    )

    goal = cursor.fetchone()

    if not goal:
        raise ValueError("Goal not found")

    cursor.execute(
        """
        SELECT COALESCE(SUM(completed_value), 0)
        AS total_completed
        FROM tasks
        WHERE goal_id = %s
        """,
        (goal_id,)
    )

    result = cursor.fetchone()

    completed = int(result["total_completed"])
    target = int(goal["target_value"])

    percentage = (
        round(completed / target * 100, 2)
        if target > 0 else 0
    )

    status = (
        "Completed"
        if target > 0 and completed >= target
        else "Active"
    )

    cursor.execute(
        """
        UPDATE goals
        SET current_value = %s,
            status = %s
        WHERE id = %s
        """,
        (completed, status, goal_id)
    )

    return {
        "goal_id": goal_id,
        "target_value": target,
        "current_value": completed,
        "completion_percentage": percentage,
        "status": status
    }
