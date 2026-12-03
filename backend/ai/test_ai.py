
import json

from .predict import predict_delay
from .nlp import analyze_remark
from .kpi import calculate_kpi
from .recommendations import analyze_bottlenecks


def display(title, result):

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    print(json.dumps(result, indent=4))


# TEST 1: Machine Learning Prediction

prediction = predict_delay(
    progress=35,
    days_remaining=2,
    pending_tasks=10,
    complexity=4,
    documents_available=0,
    approval_pending=1
)

display("TEST 1: ML DELAY PREDICTION", prediction)

assert prediction["risk_level"] == "High"


# TEST 2: NLP Remark Analysis

nlp_result = analyze_remark(
    "Waiting for officer approval"
)

display("TEST 2: NLP ANALYSIS", nlp_result)

assert nlp_result["category"] == "Approval Issue"


# TEST 3: KPI Analysis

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

kpi_result = calculate_kpi(tasks)

display("TEST 3: KPI ANALYSIS", kpi_result)

assert kpi_result["total_tasks"] == 3
assert kpi_result["completed_tasks"] == 1
assert kpi_result["overall_progress"] == 83.48


# TEST 4: Smart Recommendations

remarks = [
    "Waiting for officer approval",
    "Approval is pending",
    "Required documents are missing",
    "Server is not responding",
    "Work completed successfully"
]

recommendation_result = analyze_bottlenecks(
    remarks
)

display(
    "TEST 4: SMART RECOMMENDATIONS",
    recommendation_result
)

assert recommendation_result["major_bottleneck"] == "Approval Issue"


# FINAL RESULT

print("\n" + "=" * 60)
print("ALL AI MODULE TESTS PASSED SUCCESSFULLY!")
print("=" * 60)

print("ML Prediction Engine: WORKING")
print("NLP Analysis Engine: WORKING")
print("KPI Analysis Engine: WORKING")
print("Recommendation Engine: WORKING")

print("\nAI module is ready for backend integration.")
