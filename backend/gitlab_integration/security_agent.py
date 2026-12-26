import re


SECURITY_RULES = [
    {
        "name": "Possible hardcoded credential",
        "pattern": r"(?i)(password|passwd|api_key|secret|access_token)\s*[:=]\s*['\"][^'\"]{4,}['\"]",
        "severity": "high",
        "message": "Possible hardcoded credential. Verify whether this is a real secret."
    },
    {
        "name": "Dynamic code execution",
        "pattern": r"\b(eval|exec)\s*\(",
        "severity": "high",
        "message": "Dynamic code execution requires security review."
    },
    {
        "name": "Insecure HTTP URL",
        "pattern": r"http://(?!localhost|127\.0\.0\.1)",
        "severity": "medium",
        "message": "An unencrypted HTTP URL was introduced."
    },
    {
        "name": "TLS verification disabled",
        "pattern": r"(?i)(verify\s*=\s*False|CERT_NONE)",
        "severity": "high",
        "message": "TLS certificate verification may be disabled."
    },
    {
        "name": "Possible SQL string construction",
        "pattern": r"(?i)(execute|executemany)\s*\(\s*f['\"]",
        "severity": "high",
        "message": "Possible dynamically constructed SQL. Review parameterization."
    }
]


def analyze_security(mr_data, diffs):
    findings = []

    for item in diffs:
        file_path = item.get("new_path", "")
        diff_text = item.get("diff", "")

        for line_number, line in enumerate(diff_text.splitlines(), start=1):
            if not line.startswith("+") or line.startswith("+++"):
                continue

            added_code = line[1:]

            for rule in SECURITY_RULES:
                if re.search(rule["pattern"], added_code):
                    findings.append({
                        "rule": rule["name"],
                        "severity": rule["severity"],
                        "message": rule["message"],
                        "file": file_path,
                        "diff_line": line_number,
                        "evidence": added_code.strip()
                    })

    return {
        "agent": "Security-Focused Analyzer",
        "status": "completed",
        "analysis_type": "rule_based_prototype",
        "merge_request": mr_data.get("iid"),
        "findings_count": len(findings),
        "findings": findings,
        "note": "Pattern matches require human verification; absence of matches does not prove security."
    }
