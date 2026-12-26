from datetime import datetime, timezone


def create_consolidated_review(
    mr_data,
    context_result,
    code_result,
    security_result,
    quality_result
):
    all_findings = (
        code_result.get("findings", [])
        + security_result.get("findings", [])
    )

    return {
        "agent": "Consolidated Review Output",
        "status": "completed",
        "analysis_type": "rule_based_prototype",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "merge_request": {
            "iid": mr_data.get("iid"),
            "title": mr_data.get("title"),
            "state": mr_data.get("state"),
            "author": mr_data.get("author"),
            "source_branch": mr_data.get("source_branch"),
            "target_branch": mr_data.get("target_branch"),
            "web_url": mr_data.get("web_url")
        },
        "agent_status": {
            "context_analysis": context_result.get("status"),
            "code_review": code_result.get("status"),
            "security_analysis": security_result.get("status"),
            "quality_assessment": quality_result.get("status")
        },
        "change_summary": {
            "changed_files": context_result.get("changed_files", []),
            "added_lines": quality_result.get("added_lines", 0),
            "removed_lines": quality_result.get("removed_lines", 0)
        },
        "quality_assessment": quality_result,
        "findings_summary": {
            "total_findings": len(all_findings),
            "code_findings": len(code_result.get("findings", [])),
            "security_findings": len(security_result.get("findings", [])),
            "findings": all_findings
        },
        "review_priority": quality_result.get("priority", "unknown"),
        "final_recommendation": (
            "Human maintainer review required. "
            "Configured rule-based checks do not establish that the "
            "merge request is defect-free."
        ),
        "human_review_required": True
    }
