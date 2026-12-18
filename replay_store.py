"""Commit each event's local case state atomically in SQLite."""
import json
import os
import sqlite3
from contextlib import closing


def persistent_replay(path, engine, events, *, profile):
    # Restrict newly created files; leave an existing file's permissions intact.
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        pass
    else:
        os.close(fd)

    with closing(sqlite3.connect(path, timeout=10)) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError(f"Unsupported replay database version: {version}")
            db.execute("CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, state TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS replay_profile (id INTEGER PRIMARY KEY, value TEXT)")
            expected = json.dumps(profile, sort_keys=True)
            db.execute("INSERT OR IGNORE INTO replay_profile VALUES (1, ?)", (expected,))
            if db.execute("SELECT value FROM replay_profile WHERE id = 1").fetchone()[0] != expected:
                raise ValueError("Database belongs to a different language or model; use a new file")
            db.execute("PRAGMA user_version = 1")

        for event in events:
            case_id = event["case_id"]
            if not isinstance(case_id, str) or not case_id.strip():
                raise ValueError("case_id must be a non-empty string")
            with db:
                db.execute("BEGIN IMMEDIATE")
                old = db.execute("SELECT state FROM cases WHERE id = ?", (case_id,)).fetchone()
                # Reload under the write lock; never overwrite another writer's newer revision.
                engine.cases = {case_id: json.loads(old[0])} if old else {}
                result = engine.apply(event)
                if case_id in engine.cases:
                    new = json.dumps(engine.cases[case_id], sort_keys=True, ensure_ascii=False)
                    if not old or old[0] != new:
                        db.execute("INSERT INTO cases VALUES (?, ?) ON CONFLICT(id) "
                                   "DO UPDATE SET state = excluded.state", (case_id, new))
            yield result
