def analyze_remark(text):

    text = text.lower()

    result = {
        "status": "Normal",
        "reason": "None",
        "category": "Normal"
    }

    # Detect delay
    if "delay" in text or "delayed" in text:
        result["status"] = "Delayed"

    # Detect missing documents
    if "missing documents" in text or "documents were not" in text:
        result["reason"] = "Missing Documents"
        result["category"] = "Documentation Issue"

    # Detect approval problems
    elif "approval" in text or "approved" in text:
        result["reason"] = "Approval Delay"
        result["category"] = "Approval Issue"

    # Detect technical problems
    elif "technical" in text or "system" in text:
        result["reason"] = "Technical Problem"
        result["category"] = "Technical Issue"

    return result
