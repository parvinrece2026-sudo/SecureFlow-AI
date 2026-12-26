import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from gitlab_integration.api import router as gitlab_router
import re

from database import (
    initialize_database,
    save_scan,
    get_dashboard_stats,
    get_recent_scans,
    get_scan_details
)

initialize_database()

app = FastAPI(
    title="SECUREFLOW AI",
    description="Code security analysis and review assistant",
    version="1.2.0"
)

app.include_router(gitlab_router)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")

if frontend_url:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class ScanRequest(BaseModel):
    code: str = Field(max_length=100000)
    language: str = "python"


# Rule-based security detection library.
RULES = [
    {
        "id": "SEC001",
        "pattern": r"\beval\s*\(",
        "title": "Dynamic code execution",
        "severity": "Critical",
        "description": "eval() executes dynamically supplied expressions.",
        "recommendation": "Avoid eval(). Use safe parsing or explicit validation."
    },
    {
        "id": "SEC002",
        "pattern": r"\bexec\s*\(",
        "title": "Dynamic execution",
        "severity": "High",
        "description": "exec() executes dynamically supplied code.",
        "recommendation": "Avoid dynamic execution where possible."
    },
    {
        "id": "SEC003",
        "pattern": r"\bsubprocess\.\w+\([^)]*shell\s*=\s*True",
        "title": "Shell command execution",
        "severity": "High",
        "description": "Shell execution can introduce command injection risks.",
        "recommendation": "Prefer argument lists and avoid shell=True."
    },
    {
        "id": "SEC004",
        "pattern": r"\bpickle\.loads?\s*\(",
        "title": "Unsafe deserialization",
        "severity": "High",
        "description": "Untrusted pickle data can execute arbitrary code.",
        "recommendation": "Do not deserialize untrusted pickle data."
    },
    {
        "id": "SEC005",
        "pattern": r"\byaml\.load\s*\(",
        "title": "Potentially unsafe YAML loading",
        "severity": "High",
        "description": "yaml.load may construct unsafe Python objects.",
        "recommendation": "Use yaml.safe_load for untrusted YAML."
    },
    {
        "id": "SEC006",
        "pattern": r"""(?i)\b(password|api_key|secret|access_token)\s*=\s*['"][^'"]{4,}['"]""",
        "title": "Possible hardcoded secret",
        "severity": "Critical",
        "description": "A credential-like value appears directly in source code.",
        "recommendation": "Use environment variables or a secrets manager."
    },
    {
        "id": "SEC007",
        "pattern": r"(?i)\b(SELECT|INSERT|UPDATE|DELETE)\b.{0,200}(\+|%s\s*%)",
        "title": "Possible SQL query construction",
        "severity": "Medium",
        "description": "String-based SQL construction may introduce injection risks.",
        "recommendation": "Use parameterized database queries."
    },
    {
        "id": "SEC008",
        "pattern": r"\.innerHTML\s*=",
        "title": "Potential unsafe HTML insertion",
        "severity": "High",
        "description": "Direct HTML insertion can create cross-site scripting risks.",
        "recommendation": "Use safe text rendering or sanitize untrusted HTML."
    },
    {
        "id": "SEC009",
        "pattern": r"""(?i)(?:\b(?:hashlib\.)?(?:md5|sha1)\s*\(|\bMessageDigest\s*\.\s*getInstance\s*\(\s*["'](?:MD5|SHA-?1)["']\s*\)|\bcrypto\s*\.\s*createHash\s*\(\s*["'](?:md5|sha1)["']\s*\))""",
        "title": "Weak hashing algorithm",
        "severity": "Medium",
        "description": "MD5 and SHA-1 are not suitable for modern security-sensitive hashing.",
        "recommendation": "Use SHA-256 where appropriate. For passwords, use a dedicated password-hashing algorithm."
    },
    {
        "id": "SEC010",
        "pattern": r"\bverify\s*=\s*False\b",
        "title": "TLS certificate verification disabled",
        "severity": "High",
        "description": "Disabling certificate verification can expose connections to interception.",
        "recommendation": "Enable certificate verification and configure trusted certificates."
    },
    {
        "id": "SEC011",
        "pattern": r"(?i)\bdebug\s*=\s*True\b",
        "title": "Debug mode enabled",
        "severity": "Medium",
        "description": "Debug mode may expose internal application information.",
        "recommendation": "Disable debug mode in production environments."
    },
    {
        "id": "SEC012",
        "pattern": r"""(?i)\bverify_signature\s*=\s*False\b""",
        "title": "Token signature verification disabled",
        "severity": "Critical",
        "description": "Disabling token signature verification can allow untrusted tokens to be accepted.",
        "recommendation": "Always verify token signatures and validate the expected issuer and audience."
    }
]


# In-memory statistics.
# These reset when the backend restarts.
scan_stats = {
    "scans_run": 0,
    "total_findings": 0,
    "critical": 0,
    "high": 0,
    "medium": 0,
    "low": 0
}


@app.get("/")
def home():
    return {
        "message": "Welcome to SECUREFLOW AI",
        "status": "running",
        "version": "1.2.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "scanner": "online"
    }


@app.get("/api/dashboard")
def dashboard():
    return get_dashboard_stats()


@app.get("/api/history")
def scan_history():
    scans = get_recent_scans(8)
    return {"total": len(scans), "scans": scans}
@app.get("/api/history/{scan_id}")
def scan_details(scan_id: int):
    details = get_scan_details(scan_id)

    if details is None:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Scan not found"
        )

    return details


@app.get("/api/rules")
def get_rules():
    return {
        "total_rules": len(RULES),
        "rules": [
            {
                "id": rule["id"],
                "title": rule["title"],
                "severity": rule["severity"]
            }
            for rule in RULES
        ]
    }


@app.post("/api/scan")
def scan_code(request: ScanRequest):
    code = request.code
    findings = []

    if not code.strip():
        return {
            "status": "error",
            "message": "Please enter code to scan.",
            "language": request.language,
            "findings": [],
            "summary": {
                "total": 0,
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0
            }
        }

    # Run every security rule against the submitted source.
    for rule in RULES:
        matches = re.finditer(rule["pattern"], code)

        for match in matches:
            line_number = code.count("\n", 0, match.start()) + 1

            findings.append({
                "id": rule["id"],
                "title": rule["title"],
                "severity": rule["severity"],
                "description": rule["description"],
                "recommendation": rule["recommendation"],
                "line": line_number
            })

    # Calculate findings by severity.
    counts = {
        level: sum(
            1 for item in findings
            if item["severity"] == level
        )
        for level in ["Critical", "High", "Medium", "Low"]
    }

    summary = {
        "total": len(findings),
        "critical": counts["Critical"],
        "high": counts["High"],
        "medium": counts["Medium"],
        "low": counts["Low"]
    }

    # Save scan results permanently in SQLite.
    scan_id = save_scan(
        request.language,
        findings,
        summary
    )

    return {
        "status": "success",
        "message": "Security scan completed.",
        "scan_id": scan_id,
        "language": request.language,
        "findings": findings,
        "summary": summary
    }
