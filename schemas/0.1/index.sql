-- NOT part of the ARCA specification. Kept only until arca-tools brings its own copy; then this file is removed.
--
-- index.sqlite is OPTIONAL. It is a position index only: where each record line and each stored file sits
-- in the containers, so a reader can open a large package without scanning every segment first.
-- It is derived data and MUST be rebuildable from the containers and the manifest.
-- Search (full text, identifiers, parties) is not part of it: readers build their own indexes.
-- Written only while a run is committed; otherwise opened read-only (mode=ro, immutable=1 on read-only media).
-- STRICT tables are not used so that older readers can open the file.

-- Runs covered by this index: one row per manifest run.
CREATE TABLE run (
    run_id          TEXT PRIMARY KEY NOT NULL,
    entry_hash      TEXT NOT NULL UNIQUE      -- entry_hash of the manifest run entry
);

-- File content, one row per SHA-256: location of the stored entry for one seek and one read (spec section 4).
CREATE TABLE file (
    sha256          TEXT PRIMARY KEY NOT NULL CHECK (length(sha256) = 64),
    size            INTEGER NOT NULL CHECK (size >= 0),
    mime            TEXT,
    segment         TEXT NOT NULL,            -- container path, e.g. containers/r-<run_id>-000.zip
    header_offset   INTEGER NOT NULL CHECK (header_offset >= 0),  -- offset of the local file header
    stored_length   INTEGER NOT NULL CHECK (stored_length >= 0),  -- compressed size in the ZIP
    method          INTEGER NOT NULL DEFAULT 0  -- ZIP compression method: 0 = stored, 8 = deflate
);

-- Records: where each record line is, plus type and primary time for filtering and sorting.
CREATE TABLE record (
    record_id       TEXT PRIMARY KEY NOT NULL CHECK (length(record_id) = 32),
    type            TEXT NOT NULL,
    run_id          TEXT NOT NULL REFERENCES run(run_id),
    device_id       TEXT,                     -- device of the record (its device_id, or the run's only device); null if the run has none
    ts_utc          TEXT,                     -- one chosen timestamp, for sorting only (spec 6.3)
    segment         TEXT NOT NULL,            -- container path
    entry           TEXT NOT NULL,            -- e.g. records.jsonl or records-001.jsonl
    line            INTEGER NOT NULL CHECK (line >= 1)  -- line number in the entry, counted from 1
);

-- Required indexes.
CREATE INDEX record_type_ts      ON record(type, ts_utc);
CREATE INDEX record_run          ON record(run_id);
CREATE INDEX record_device_ts    ON record(device_id, ts_utc);
