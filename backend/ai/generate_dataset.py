
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "datasets"
DATA_DIR.mkdir(exist_ok=True)

rng = np.random.default_rng(42)

records = []

for i in range(3000):

    target = int(rng.integers(20, 201))
    completed = int(rng.integers(0, target))

    progress = round(completed / target * 100, 2)

    days_remaining = int(rng.integers(1, 31))
    pending_tasks = int(rng.integers(1, 16))
    complexity = int(rng.integers(1, 6))

    documents_available = int(rng.integers(0, 2))
    approval_pending = int(rng.integers(0, 2))

    risk = (
        (100 - progress) / 100 * 2
        + pending_tasks * 0.10
        + complexity * 0.25
        + (1 - documents_available) * 0.8
        + approval_pending * 0.8
        - days_remaining * 0.12
        - 1.5
    )

    probability = 1 / (1 + np.exp(-risk))
    delayed = int(rng.random() < probability)

    records.append({
        "task_id": i + 1,
        "target": target,
        "completed": completed,
        "progress": progress,
        "days_remaining": days_remaining,
        "pending_tasks": pending_tasks,
        "complexity": complexity,
        "documents_available": documents_available,
        "approval_pending": approval_pending,
        "delayed": delayed
    })

df = pd.DataFrame(records)

df.to_csv(
    DATA_DIR / "government_tasks.csv",
    index=False
)

print("Dataset generated successfully!")
print("Dataset shape:", df.shape)
print(df.head())

print("\nTarget distribution:")
print(df["delayed"].value_counts())
