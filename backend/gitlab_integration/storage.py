import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


import os

DB_PATH = Path(
    os.getenv(
        "SECUREFLOW_GITLAB_DB_PATH",
        str(Path(__file__).resolve().parent / "gitlab_mrs.db")
    )
).resolve()

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def initialize_gitlab_database():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS gitlab_merge_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project TEXT NOT NULL,
                mr_iid INTEGER NOT NULL,
                title TEXT,
                state TEXT,
                mr_data TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                UNIQUE(project, mr_iid)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS gitlab_merge_request_diffs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project TEXT NOT NULL,
                mr_iid INTEGER NOT NULL,
                old_path TEXT,
                new_path TEXT,
                diff_data TEXT,
                FOREIGN KEY(project, mr_iid)
                    REFERENCES gitlab_merge_requests(project, mr_iid)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS gitlab_mr_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project TEXT NOT NULL,
                mr_iid INTEGER NOT NULL,
                reviewed_priority TEXT NOT NULL
                    CHECK(reviewed_priority IN ('normal', 'medium', 'high')),
                features TEXT NOT NULL,
                review_notes TEXT,
                reviewed_at TEXT NOT NULL,
                UNIQUE(project, mr_iid),
                FOREIGN KEY(project, mr_iid)
                    REFERENCES gitlab_merge_requests(project, mr_iid)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()


def save_merge_request(project, mr_data, diffs):
    initialize_gitlab_database()

    mr_iid = mr_data["iid"]
    fetched_at = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            INSERT INTO gitlab_merge_requests
                (project, mr_iid, title, state, mr_data, fetched_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(project, mr_iid) DO UPDATE SET
                title = excluded.title,
                state = excluded.state,
                mr_data = excluded.mr_data,
                fetched_at = excluded.fetched_at
        """, (
            project,
            mr_iid,
            mr_data.get("title"),
            mr_data.get("state"),
            json.dumps(mr_data),
            fetched_at
        ))

        connection.execute("""
            DELETE FROM gitlab_merge_request_diffs
            WHERE project = ? AND mr_iid = ?
        """, (project, mr_iid))

        for item in diffs:
            connection.execute("""
                INSERT INTO gitlab_merge_request_diffs
                    (project, mr_iid, old_path, new_path, diff_data)
                VALUES (?, ?, ?, ?, ?)
            """, (
                project,
                mr_iid,
                item.get("old_path"),
                item.get("new_path"),
                item.get("diff", "")
            ))

        connection.commit()

    return {
        "project": project,
        "mr_iid": mr_iid,
        "saved_files": len(diffs),
        "fetched_at": fetched_at
    }


def get_merge_request(project, mr_iid):
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        mr = connection.execute("""
            SELECT * FROM gitlab_merge_requests
            WHERE project = ? AND mr_iid = ?
        """, (project, mr_iid)).fetchone()

        if mr is None:
            return None

        diffs = connection.execute("""
            SELECT old_path, new_path, diff_data
            FROM gitlab_merge_request_diffs
            WHERE project = ? AND mr_iid = ?
        """, (project, mr_iid)).fetchall()

        return {
            "project": mr["project"],
            "mr_iid": mr["mr_iid"],
            "mr_data": json.loads(mr["mr_data"]),
            "diffs": [
                {
                    "old_path": item["old_path"],
                    "new_path": item["new_path"],
                    "diff": item["diff_data"]
                }
                for item in diffs
            ],
            "fetched_at": mr["fetched_at"]
        }



def save_mr_feedback(project, mr_iid, reviewed_priority, features, review_notes=None):
    initialize_gitlab_database()

    reviewed_at = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        exists = connection.execute("""
            SELECT 1 FROM gitlab_merge_requests
            WHERE project = ? AND mr_iid = ?
        """, (project, mr_iid)).fetchone()

        if exists is None:
            raise ValueError("Merge request must be fetched before feedback.")

        try:
            connection.execute("""
                INSERT INTO gitlab_mr_feedback
                    (project, mr_iid, reviewed_priority, features,
                     review_notes, reviewed_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                project,
                mr_iid,
                reviewed_priority,
                json.dumps(features),
                review_notes,
                reviewed_at
            ))
            connection.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                "Human feedback already exists for this merge request."
            ) from exc

    return {
        "project": project,
        "mr_iid": mr_iid,
        "reviewed_priority": reviewed_priority,
        "reviewed_at": reviewed_at
    }


def get_mr_feedback(project, mr_iid):
    initialize_gitlab_database()

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        row = connection.execute("""
            SELECT * FROM gitlab_mr_feedback
            WHERE project = ? AND mr_iid = ?
        """, (project, mr_iid)).fetchone()

        if row is None:
            return None

        return {
            "project": row["project"],
            "mr_iid": row["mr_iid"],
            "reviewed_priority": row["reviewed_priority"],
            "features": json.loads(row["features"]),
            "review_notes": row["review_notes"],
            "reviewed_at": row["reviewed_at"]
        }
