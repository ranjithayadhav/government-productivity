
from collections import Counter
from .nlp import analyze_remark


def generate_recommendation(category):

    recommendations = {

        "Documentation Issue":
            "Request missing documents and verify document completeness.",

        "Approval Issue":
            "Notify the responsible officer and review pending approvals.",

        "Technical Issue":
            "Report the technical problem to the IT support team.",

        "Workload Issue":
            "Review workload distribution and consider additional resources.",

        "Coordination Issue":
            "Improve communication and follow up with the concerned department.",

        "Normal":
            "Continue the current workflow and monitor progress.",

        "Unknown":
            "Request additional information and perform manual review."
    }

    return recommendations.get(
        category,
        "Manual review required."
    )


def analyze_bottlenecks(remarks):

    insights = []
    categories = []

    for remark in remarks:

        result = analyze_remark(remark)

        category = result["category"]

        recommendation = generate_recommendation(
            category
        )

        if category not in ["Normal", "Unknown"]:
            categories.append(category)

        insights.append({
            "remark": remark,
            "status": result["status"],
            "reason": result["reason"],
            "category": category,
            "confidence": result["confidence"],
            "recommendation": recommendation
        })

    counts = Counter(categories)

    major_bottleneck = (
        counts.most_common(1)[0][0]
        if counts
        else "None identified"
    )

    return {
        "total_remarks": len(remarks),
        "bottleneck_counts": dict(counts),
        "major_bottleneck": major_bottleneck,
        "insights": insights
    }


if __name__ == "__main__":

    remarks = [
        "Required documents are missing",
        "Waiting for officer approval",
        "Approval is pending",
        "The server is not responding",
        "Too many pending tasks",
        "Waiting for another department",
        "Work completed successfully"
    ]

    result = analyze_bottlenecks(remarks)

    print("===== SMART RECOMMENDATION ENGINE =====")

    print("\nTotal remarks:", result["total_remarks"])

    print("\nBottleneck distribution:")

    for category, count in result["bottleneck_counts"].items():
        print(category, ":", count)

    print("\nMajor bottleneck:", result["major_bottleneck"])

    print("\n===== DETAILED AI INSIGHTS =====")

    for insight in result["insights"]:

        print("\nRemark:", insight["remark"])
        print("Status:", insight["status"])
        print("Category:", insight["category"])
        print("Confidence:", insight["confidence"])
        print("Recommendation:", insight["recommendation"])
        print("-" * 50)
