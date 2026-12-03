
import joblib

from pathlib import Path
from functools import lru_cache

BASE_DIR = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def load_nlp_model():
    return joblib.load(
        BASE_DIR / "models/nlp_model.pkl"
    )


def analyze_remark(text):

    if not isinstance(text, str) or not text.strip():
        return {
            "status": "Unknown",
            "reason": "No remark provided",
            "category": "Unknown",
            "confidence": None
        }

    model = load_nlp_model()

    category = str(model.predict([text])[0])

    probabilities = model.predict_proba([text])[0]

    confidence = round(float(max(probabilities)) * 100, 2)

    reasons = {
        "Documentation Issue": "Missing or incomplete documents",
        "Approval Issue": "Pending approval",
        "Technical Issue": "Technical problem",
        "Workload Issue": "High workload",
        "Coordination Issue": "Department coordination problem",
        "Normal": "No issue identified"
    }

    if confidence < 35:
        category = "Unknown"

    if category == "Normal":
        status = "Normal"

    elif category == "Unknown":
        status = "Needs Review"

    else:
        status = "Potential Bottleneck"

    return {
        "status": status,
        "reason": reasons.get(
            category,
            "Manual review required"
        ),
        "category": category,
        "confidence": confidence
    }


if __name__ == "__main__":

    remarks = [
        "The officer has not approved the application",
        "Required documents are missing",
        "The server is not responding",
        "There are too many pending tasks",
        "Waiting for another department",
        "Work completed successfully"
    ]

    print("===== NLP REMARK ANALYSIS =====")

    for remark in remarks:

        print("\nRemark:", remark)

        result = analyze_remark(remark)

        print("Status:", result["status"])
        print("Reason:", result["reason"])
        print("Category:", result["category"])
        print("Confidence:", result["confidence"])

    print("\n===== INTERACTIVE NLP TEST =====")
    print("Type exit to stop testing.")

    while True:

        remark = input("\nEnter employee remark: ")

        if remark.lower().strip() == "exit":
            break

        result = analyze_remark(remark)

        for key, value in result.items():
            print(key, ":", value)
