import re
from pathlib import PurePosixPath


def analyze_mr_context(mr_data, diffs):
    """Build structured context for a GitLab Merge Request."""

    files = []
    total_added = 0
    total_removed = 0
    dependency_changes = []

    for item in diffs:
        diff_text = item.get("diff", "")
        old_path = item.get("old_path", "")
        new_path = item.get("new_path", "")

        added = 0
        removed = 0

        for line in diff_text.splitlines():
            if line.startswith("+++") or line.startswith("---"):
                continue
            if line.startswith("+"):
                added += 1
            elif line.startswith("-"):
                removed += 1

        total_added += added
        total_removed += removed

        extension = PurePosixPath(new_path).suffix.lower()

        files.append({
            "old_path": old_path,
            "new_path": new_path,
            "extension": extension or "no extension",
            "added_lines": added,
            "removed_lines": removed,
            "new_file": item.get("new_file", False),
            "deleted_file": item.get("deleted_file", False),
            "renamed_file": item.get("renamed_file", False)
        })

        for line in diff_text.splitlines():
            match = re.match(
                r"^[-+]\s*([A-Za-z0-9_.-]+)\s+\(([^)]+)\)",
                line
            )
            if match:
                dependency_changes.append({
                    "package": match.group(1),
                    "version": match.group(2),
                    "change": "added" if line.startswith("+") else "removed"
                })

    # Remove duplicate dependency entries while preserving their order.
    unique_changes = []
    seen_changes = set()

    for item in dependency_changes:
        key = (item["package"], item["version"], item["change"])
        if key not in seen_changes:
            seen_changes.add(key)
            unique_changes.append(item)

    dependency_changes = unique_changes

    return {
        "agent": "MR Context Analyzer",
        "status": "completed",
        "analysis_type": "rule_based_prototype",
        "merge_request": {
            "iid": mr_data.get("iid"),
            "title": mr_data.get("title"),
            "state": mr_data.get("state"),
            "author": mr_data.get("author"),
            "source_branch": mr_data.get("source_branch"),
            "target_branch": mr_data.get("target_branch"),
            "web_url": mr_data.get("web_url")
        },
        "change_summary": {
            "files_changed": len(files),
            "lines_added": total_added,
            "lines_removed": total_removed,
            "dependency_changes_detected": len(dependency_changes)
        },
        "changed_files": files,
        "dependency_changes": dependency_changes
    }
