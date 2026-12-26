import json
import urllib.parse
import urllib.request
import urllib.error


GITLAB_API = "https://gitlab.com/api/v4"


def get_merge_request(project, mr_iid):
    """
    Retrieve a public GitLab Merge Request.
    Read-only API request. No token required for public projects.
    """
    encoded_project = urllib.parse.quote(project, safe="")
    url = f"{GITLAB_API}/projects/{encoded_project}/merge_requests/{mr_iid}"

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SecureFlow-AI/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))

        return {
            "iid": data.get("iid"),
            "project_id": data.get("project_id"),
            "title": data.get("title"),
            "description": data.get("description"),
            "state": data.get("state"),
            "source_branch": data.get("source_branch"),
            "target_branch": data.get("target_branch"),
            "author": data.get("author", {}).get("name"),
            "created_at": data.get("created_at"),
            "updated_at": data.get("updated_at"),
            "web_url": data.get("web_url"),
        }

    except urllib.error.HTTPError as error:
        raise RuntimeError(f"GitLab API returned HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not connect to GitLab: {error.reason}") from error


if __name__ == "__main__":
    mr = get_merge_request("gitlab-org/gitlab", 286707)
    print(json.dumps(mr, indent=4))


def get_merge_request_diffs(project, mr_iid):
    """
    Retrieve changed-file diffs for a GitLab Merge Request.
    This function only reads data; it does not modify GitLab.
    """
    encoded_project = urllib.parse.quote(project, safe="")
    url = (
        f"{GITLAB_API}/projects/{encoded_project}"
        f"/merge_requests/{mr_iid}/diffs?per_page=20"
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SecureFlow-AI/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        return [
            {
                "old_path": item.get("old_path"),
                "new_path": item.get("new_path"),
                "new_file": item.get("new_file"),
                "renamed_file": item.get("renamed_file"),
                "deleted_file": item.get("deleted_file"),
                "diff": item.get("diff", "")
            }
            for item in data
        ]

    except urllib.error.HTTPError as error:
        raise RuntimeError(f"GitLab diff API returned HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not retrieve MR diffs: {error.reason}") from error
