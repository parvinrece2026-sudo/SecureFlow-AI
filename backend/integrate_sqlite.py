from pathlib import Path

path = Path("main.py")
code = path.read_text(encoding="utf-8-sig")

old_import = "import re"
new_import = """import re

from database import (
    initialize_database,
    save_scan,
    get_dashboard_stats,
    get_recent_scans
)

initialize_database()"""

if "from database import" not in code:
    if old_import not in code:
        raise RuntimeError("Import location not found.")
    code = code.replace(old_import, new_import, 1)

old_dashboard = """@app.get("/api/dashboard")
def dashboard():
    return scan_stats"""

new_dashboard = """@app.get("/api/dashboard")
def dashboard():
    return get_dashboard_stats()


@app.get("/api/history")
def scan_history():
    scans = get_recent_scans(8)
    return {"total": len(scans), "scans": scans}"""

if old_dashboard in code:
    code = code.replace(old_dashboard, new_dashboard, 1)
elif "def dashboard():" not in code:
    raise RuntimeError("Dashboard endpoint not found.")

start = code.find("    # Update dashboard statistics.")
if start != -1:
    end = code.find("    return {", start)
    if end == -1:
        raise RuntimeError("Scan response not found.")

    code = code[:start] + """    # Save scan results permanently in SQLite.
    scan_id = save_scan(
        request.language,
        findings,
        summary
    )

""" + code[end:]

response_marker = '"message": "Security scan completed.",'
if response_marker in code:
    if '"scan_id": scan_id,' not in code:
        code = code.replace(
            response_marker,
            response_marker + '\n        "scan_id": scan_id,',
            1
        )

path.write_text(code, encoding="utf-8")
print("SQLite integration changes applied.")
