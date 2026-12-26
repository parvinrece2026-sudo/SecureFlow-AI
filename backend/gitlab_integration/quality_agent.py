def assess_quality_and_priority(mr_data, context_result, code_result, security_result):
    changed_files = context_result.get("changed_files", [])
    code_findings = code_result.get("findings", [])
    security_findings = security_result.get("findings", [])

    added_lines = sum(item.get("added_lines", 0) for item in changed_files)
    removed_lines = sum(item.get("removed_lines", 0) for item in changed_files)

    high_security = sum(1 for item in security_findings if item.get("severity") == "high")
    high_code = sum(1 for item in code_findings if item.get("severity") == "high")

    total_findings = len(code_findings) + len(security_findings)

    if high_security > 0:
        priority = "high"
    elif high_code > 0 or total_findings >= 5:
        priority = "medium"
    else:
        priority = "normal"

    quality_notes = [
        f"{len(changed_files)} changed file(s) detected.",
        f"{added_lines} added line(s) and {removed_lines} removed line(s).",
        f"{total_findings} finding(s) reported by configured checks."
    ]

    return {
        "agent": "Quality & Priority Assessment",
        "status": "completed",
        "analysis_type": "rule_based_prototype",
        "merge_request": mr_data.get("iid"),
        "changed_files_count": len(changed_files),
        "added_lines": added_lines,
        "removed_lines": removed_lines,
        "code_findings_count": len(code_findings),
        "security_findings_count": len(security_findings),
        "priority": priority,
        "quality_notes": quality_notes,
        "note": "Priority is a prototype heuristic, not a validated risk score. Human review is required."
    }
