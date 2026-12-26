import re


def analyze_code_review(mr_data, diffs):
    findings = []
    files_analyzed = 0

    patterns = [
        {
            "name": "TODO marker",
            "pattern": r"\bTODO\b",
            "severity": "low",
            "message": "A TODO marker was introduced or modified."
        },
        {
            "name": "FIXME marker",
            "pattern": r"\bFIXME\b",
            "severity": "medium",
            "message": "A FIXME marker requires maintainer attention."
        },
        {
            "name": "Debug print statement",
            "pattern": r"\bprint\s*\(",
            "severity": "low",
            "message": "A print statement appears in added code."
        },
        {
            "name": "Broad exception handling",
            "pattern": r"except\s*:",
            "severity": "medium",
            "message": "A broad exception handler may hide errors."
        }
    ]

    for item in diffs:
        files_analyzed += 1
        diff_text = item.get("diff", "")
        file_path = item.get("new_path", "")

        for line_number, line in enumerate(diff_text.splitlines(), start=1):
            if not line.startswith("+") or line.startswith("+++"):
                continue

            added_code = line[1:]

            for rule in patterns:
                if re.search(rule["pattern"], added_code, re.IGNORECASE):
                    findings.append({
                        "rule": rule["name"],
                        "severity": rule["severity"],
                        "message": rule["message"],
                        "file": file_path,
                        "diff_line": line_number,
                        "evidence": added_code.strip()
                    })

    recommendations = []

    if not diffs:
        recommendations.append("No diff data was available for review.")

    if not findings:
        recommendations.append(
            "No configured code-review patterns were detected. "
            "This does not prove the changes are defect-free."
        )

    return {
        "agent": "Code Review Analyzer",
        "status": "completed",
        "analysis_type": "rule_based_prototype",
        "merge_request": mr_data.get("iid"),
        "files_analyzed": files_analyzed,
        "findings_count": len(findings),
        "findings": findings,
        "recommendations": recommendations
    }
