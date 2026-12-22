PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS projects(
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    goal TEXT NOT NULL,
    data TEXT NOT NULL CHECK(json_valid(data)),
    revision INTEGER NOT NULL DEFAULT 1,
    created TEXT NOT NULL, updated TEXT NOT NULL, editor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS objects(
    id TEXT PRIMARY KEY,
    project TEXT NOT NULL REFERENCES projects(id),
    kind TEXT NOT NULL,
    data TEXT NOT NULL CHECK(json_valid(data)),
    revision INTEGER NOT NULL DEFAULT 1,
    created TEXT NOT NULL, updated TEXT NOT NULL, editor TEXT NOT NULL,
    UNIQUE(project,id)
);
CREATE INDEX IF NOT EXISTS object_kind ON objects(project,kind);
CREATE UNIQUE INDEX IF NOT EXISTS single_session ON objects(json_extract(data,'$.thread'))
 WHERE kind='binding' AND json_extract(data,'$.active')=1;
CREATE UNIQUE INDEX IF NOT EXISTS single_idea_binding ON objects(project,json_extract(data,'$.idea'))
 WHERE kind='binding' AND json_extract(data,'$.active')=1;
CREATE UNIQUE INDEX IF NOT EXISTS single_summary ON objects(project,json_extract(data,'$.event'))
 WHERE kind='memory' AND json_extract(data,'$.event') IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS one_dispatch ON objects(project,json_extract(data,'$.dispatch_key'))
 WHERE kind='task' AND json_extract(data,'$.dispatch_key') IS NOT NULL;
CREATE TABLE IF NOT EXISTS edges(
    id TEXT PRIMARY KEY, project TEXT NOT NULL, parent TEXT NOT NULL, child TEXT NOT NULL,
    data TEXT NOT NULL CHECK(json_valid(data)), created TEXT NOT NULL, editor TEXT NOT NULL,
    FOREIGN KEY(project,parent) REFERENCES objects(project,id),
    FOREIGN KEY(project,child) REFERENCES objects(project,id),
    UNIQUE(project,parent,child), CHECK(parent!=child)
);
CREATE TRIGGER IF NOT EXISTS edge_check BEFORE INSERT ON edges BEGIN
    SELECT RAISE(ABORT,'NOT_IDEA') WHERE
        (SELECT kind FROM objects WHERE id=NEW.parent)!='idea' OR
        (SELECT kind FROM objects WHERE id=NEW.child)!='idea';
    SELECT RAISE(ABORT,'CYCLE') WHERE EXISTS (
        WITH RECURSIVE ancestors(id) AS (
            SELECT NEW.parent UNION
            SELECT parent FROM edges JOIN ancestors ON child=ancestors.id WHERE project=NEW.project
        ) SELECT 1 FROM ancestors WHERE id=NEW.child
    );
END;
CREATE TABLE IF NOT EXISTS events(
    seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT REFERENCES projects(id),
    topic TEXT NOT NULL, target TEXT, data TEXT NOT NULL CHECK(json_valid(data)),
    request TEXT NOT NULL, actor TEXT NOT NULL, cause INTEGER REFERENCES events(seq),
    created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS event_lookup ON events(project,seq);
CREATE INDEX IF NOT EXISTS event_target ON events(target,seq);
CREATE TRIGGER IF NOT EXISTS append_only_events BEFORE UPDATE ON events BEGIN
    SELECT RAISE(ABORT,'APPEND_ONLY');
END;
CREATE TRIGGER IF NOT EXISTS no_event_delete BEFORE DELETE ON events BEGIN
    SELECT RAISE(ABORT,'APPEND_ONLY');
END;
CREATE TABLE IF NOT EXISTS receipts(
    request TEXT PRIMARY KEY, actor TEXT NOT NULL, digest TEXT NOT NULL,
    project TEXT, result TEXT NOT NULL, created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS authorities(
    digest TEXT PRIMARY KEY, actor TEXT NOT NULL, project TEXT REFERENCES projects(id),
    scope TEXT NOT NULL, expires REAL NOT NULL, dead INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings(name TEXT PRIMARY KEY, revision INTEGER NOT NULL,
    data TEXT NOT NULL, editor TEXT NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS controllers(
    controller TEXT NOT NULL,project TEXT NOT NULL REFERENCES projects(id),
    expires REAL NOT NULL, PRIMARY KEY(controller,project)
);
CREATE TABLE IF NOT EXISTS operations(
    request TEXT PRIMARY KEY, actor TEXT NOT NULL, project TEXT, action TEXT NOT NULL,
    digest TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL
);
PRAGMA user_version=1;
