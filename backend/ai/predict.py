
import pandas as pd
import joblib

from pathlib import Path
from functools import lru_cache

BASE_DIR = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(
        BASE_DIR / "models/delay_model.pkl"
    )


def predict_delay(
    progress,
    days_remaining,
    pending_tasks,
    complexity,
    documents_available,
    approval_pending
):

    if not 0 <= progress <= 100:
        raise ValueError("Invalid progress")

    if pending_tasks < 0 or not 1 <= complexity <= 5:
        raise ValueError("Invalid workload or complexity")

    if documents_available not in (0, 1) or approval_pending not in (0, 1):
        raise ValueError("Invalid document or approval status")

    if progress == 100:
        return {
            "prediction": "Completed",
            "delay_probability": None,
            "risk_level": "Not applicable"
        }

    if days_remaining <= 0:
        return {
            "prediction": "Deadline reached or passed",
            "delay_probability": None,
            "risk_level": "Needs review"
        }

    data = pd.DataFrame([{
        "progress": progress,
        "days_remaining": days_remaining,
        "pending_tasks": pending_tasks,
        "complexity": complexity,
        "documents_available": documents_available,
        "approval_pending": approval_pending
    }])

    model = load_model()

    probability = model.predict_proba(data)[0][1]

    percentage = round(float(probability) * 100, 2)
    
    if percentage >= 70:
        risk = "High"
    elif percentage >= 40:
        risk = "Medium"
    else:
        risk = "Low"

    return {
        "prediction": (
            "Risk of delay"
            if probability >= 0.5
            else "Likely on time"
        ),
        "delay_probability": percentage,
        "risk_level": risk
    }


if __name__ == "__main__":

    print("\n===== TEST 1: HIGH RISK TASK =====")

    print(predict_delay(
        progress=35,
        days_remaining=2,
        pending_tasks=10,
        complexity=4,
        documents_available=0,
        approval_pending=1
    ))

    print("\n===== TEST 2: LOW RISK TASK =====")

    print(predict_delay(
        progress=90,
        days_remaining=20,
        pending_tasks=2,
        complexity=1,
        documents_available=1,
        approval_pending=0
    ))

    print("\n===== TEST 3: COMPLETED TASK =====")

    print(predict_delay(
        progress=100,
        days_remaining=5,
        pending_tasks=2,
        complexity=2,
        documents_available=1,
        approval_pending=0
    ))
