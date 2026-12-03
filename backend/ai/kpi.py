
def calculate_kpi(tasks):

    total_tasks = len(tasks)

    total_target = 0
    completed_units = 0
    completed_tasks = 0

    for task in tasks:

        target = task["target"]
        completed = task["completed"]

        if target < 0 or completed < 0 or completed > target:
            raise ValueError("Invalid task values")

        total_target += target
        completed_units += completed

        if target > 0 and completed >= target:
            completed_tasks += 1

    pending_tasks = total_tasks - completed_tasks

    overall_progress = (
        round(completed_units / total_target * 100, 2)
        if total_target > 0
        else 0
    )

    completion_rate = (
        round(completed_tasks / total_tasks * 100, 2)
        if total_tasks > 0
        else 0
    )

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "total_target": total_target,
        "completed_units": completed_units,
        "overall_progress": overall_progress,
        "completion_rate": completion_rate
    }


if __name__ == "__main__":

    tasks = [
        {
            "task_name": "Application Verification",
            "target": 100,
            "completed": 72
        },
        {
            "task_name": "Document Processing",
            "target": 80,
            "completed": 70
        },
        {
            "task_name": "Certificate Issuing",
            "target": 50,
            "completed": 50
        }
    ]

    result = calculate_kpi(tasks)

    print("===== GOVERNMENT KPI ANALYSIS =====")

    for key, value in result.items():
        print(key, ":", value)
