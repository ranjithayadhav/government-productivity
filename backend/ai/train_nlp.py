
import joblib

from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

BASE_DIR = Path(__file__).resolve().parent

MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(exist_ok=True)

training_data = {

    "Documentation Issue": [
        "Required documents are missing",
        "Documents were not submitted",
        "Waiting for supporting documents",
        "Application has incomplete documents",
        "Necessary certificates are unavailable",
        "Files have not been received",
        "Records are missing",
        "Applicant has not provided paperwork",
        "Incomplete application form",
        "Supporting files are unavailable"
    ],

    "Approval Issue": [
        "Waiting for officer approval",
        "Approval is pending",
        "File has not been approved",
        "Waiting for authorization",
        "Manager has not approved the request",
        "Permission is pending",
        "Waiting for signature",
        "Request requires senior approval",
        "Approval process is taking time",
        "Awaiting administrative clearance"
    ],

    "Technical Issue": [
        "Server is not responding",
        "System is not working",
        "Network connection failed",
        "Website is unavailable",
        "Software error occurred",
        "Database connection failed",
        "Application keeps crashing",
        "Internet connectivity problem",
        "Unable to access the portal",
        "Technical problem in the system"
    ],

    "Workload Issue": [
        "Too many pending tasks",
        "High number of applications",
        "Insufficient staff available",
        "Heavy workload",
        "Unable to manage all assignments",
        "Too much work assigned",
        "Staff shortage",
        "Many requests are pending",
        "Additional manpower is required",
        "Large volume of pending applications"
    ],

    "Coordination Issue": [
        "Waiting for another department",
        "No response from other department",
        "Interdepartmental communication problem",
        "Waiting for team response",
        "Information not shared by another office",
        "Department has not responded",
        "Coordination between teams is pending",
        "Waiting for external agency response",
        "Communication gap between departments",
        "Another office has not sent information"
    ],

    "Normal": [
        "Task is progressing normally",
        "Work completed successfully",
        "No issues reported",
        "Everything is working properly",
        "Task completed on time",
        "Work is going as planned",
        "All requirements are satisfied",
        "Processing is proceeding smoothly",
        "No problems encountered",
        "Assignment successfully completed"
    ]
}

texts = []
labels = []

for category, sentences in training_data.items():
    for sentence in sentences:
        texts.append(sentence)
        labels.append(category)

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True
        )
    ),
    (
        "classifier",
        LogisticRegression(
            max_iter=1000,
            C=10
        )
    )
])

model.fit(texts, labels)

joblib.dump(
    model,
    MODEL_DIR / "nlp_model.pkl"
)

print("NLP model trained successfully!")
print("Training sentences:", len(texts))
print("Categories:", len(training_data))

print("\nAvailable categories:")

for category in training_data:
    print("-", category)

print("\nNLP model saved successfully!")
