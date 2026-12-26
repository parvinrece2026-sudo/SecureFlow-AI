import os
import sqlite3
from pathlib import Path

DB_PATH = Path(
    os.getenv(
        "SECUREFLOW_DB_PATH",
        str(Path(__file__).resolve().parent / "secureflow.db")
    )
).resolve()

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                language TEXT NOT NULL,
                scanned_at TEXT DEFAULT CURRENT_TIMESTAMP,
                total_findings INTEGER NOT NULL DEFAULT 0,
                critical INTEGER NOT NULL DEFAULT 0,
                high INTEGER NOT NULL DEFAULT 0,
                medium INTEGER NOT NULL DEFAULT 0,
                low INTEGER NOT NULL DEFAULT 0
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS security_findings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_id INTEGER NOT NULL,
                rule_id TEXT NOT NULL,
                title TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT,
                recommendation TEXT,
                line_number INTEGER NOT NULL,
                FOREIGN KEY (scan_id)
                    REFERENCES scan_history(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_findings_scan_id
            ON security_findings(scan_id)
        """)


def save_scan(language, findings, summary):
    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO scan_history (
                language, total_findings,
                critical, high, medium, low
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            language,
            summary["total"],
            summary["critical"],
            summary["high"],
            summary["medium"],
            summary["low"]
        ))

        scan_id = cursor.lastrowid

        for finding in findings:
            connection.execute("""
                INSERT INTO security_findings (
                    scan_id, rule_id, title, severity,
                    description, recommendation, line_number
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                scan_id,
                finding["id"],
                finding["title"],
                finding["severity"],
                finding["description"],
                finding["recommendation"],
                finding["line"]
            ))

        return scan_id


def get_dashboard_stats():
    with get_connection() as connection:
        totals = connection.execute("""
            SELECT
                COUNT(*) AS scans_run,
                COALESCE(SUM(total_findings), 0) AS total_findings
            FROM scan_history
        """).fetchone()

        latest = connection.execute("""
            SELECT critical, high, medium, low
            FROM scan_history
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        return {
            "scans_run": totals["scans_run"],
            "total_findings": totals["total_findings"],
            "critical": latest["critical"] if latest else 0,
            "high": latest["high"] if latest else 0,
            "medium": latest["medium"] if latest else 0,
            "low": latest["low"] if latest else 0
        }


def get_recent_scans(limit=8):
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                id, language, scanned_at, total_findings,
                critical, high, medium, low
            FROM scan_history
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


def get_scan_details(scan_id):
    with get_connection() as connection:
        scan = connection.execute("""
            SELECT
                id, language, scanned_at, total_findings,
                critical, high, medium, low
            FROM scan_history
            WHERE id = ?
        """, (scan_id,)).fetchone()

        if scan is None:
            return None

        findings = connection.execute("""
            SELECT
                rule_id AS id,
                title,
                severity,
                description,
                recommendation,
                line_number AS line
            FROM security_findings
            WHERE scan_id = ?
            ORDER BY id ASC
        """, (scan_id,)).fetchall()

        return {
            "scan": dict(scan),
            "findings": [dict(row) for row in findings]
        }

if __name__ == "__main__":
    initialize_database()
    print("SECUREFLOW AI database initialized.")
    print("Database location:", DB_PATH)
