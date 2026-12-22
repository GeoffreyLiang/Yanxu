"""仅受控客户端共享的请求槽。调用方必须在确认上游终止后才能释放。"""

import time
import uuid

DDL = """
CREATE TABLE IF NOT EXISTS request_pool(
    ref TEXT PRIMARY KEY, client TEXT NOT NULL, state TEXT NOT NULL,
    qtime REAL NOT NULL, updated REAL NOT NULL, project TEXT, run TEXT,
    CHECK(state IN ('queued','active','unknown','closed'))
);
CREATE INDEX IF NOT EXISTS pool_state ON request_pool(state,qtime);
"""


def counts(db):
    n = dict(db.execute("SELECT state,count(*) FROM request_pool GROUP BY state"))
    return dict(
        active=n.get("active", 0),
        unknown=n.get("unknown", 0),
        queued=n.get("queued", 0),
        limit=15,
        global_verified=False,
    )


def take(db, client, project=None, run=None):
    """Caller holds BEGIN IMMEDIATE. FIFO across all controlled clients."""
    ref = "api_" + uuid.uuid4().hex
    now = time.time()
    db.execute(
        "INSERT INTO request_pool VALUES(?,?,'queued',?,?,?,?)",
        (ref, client, now, now, project, run),
    )
    return poll(db, client, ref)


def poll(db, client, ref):
    row = db.execute(
        "SELECT state FROM request_pool WHERE ref=? AND client=?", (ref, client)
    ).fetchone()
    if not row:
        raise PermissionError("未知请求或非所有者")
    if row[0] == "queued":
        n = counts(db)
        first = db.execute(
            "SELECT ref FROM request_pool WHERE state='queued' ORDER BY qtime,rowid LIMIT 1"
        ).fetchone()
        if n["active"] + n["unknown"] < 15 and first and first[0] == ref:
            db.execute(
                "UPDATE request_pool SET state='active',updated=? WHERE ref=?", (time.time(), ref)
            )
            return {"ref": ref, "state": "active"}
    return {"ref": ref, "state": row[0]}


def end(db, client, ref, confirmed):
    row = db.execute(
        "SELECT state FROM request_pool WHERE ref=? AND client=?", (ref, client)
    ).fetchone()
    if not row:
        raise PermissionError("未知请求或非所有者")
    state = "closed" if confirmed or row[0] in ("queued", "closed") else "unknown"
    db.execute("UPDATE request_pool SET state=?,updated=? WHERE ref=?", (state, time.time(), ref))
    return {"ref": ref, "state": state}
