-- ARCA index.sqlite DDL (spec section 5), schema version 0.1.0
--
-- The index is derived data: it MUST be rebuildable from the containers and the manifest.
-- Written only while a run is committed; otherwise opened read-only (mode=ro, immutable=1 on read-only media).
-- Requires SQLite with FTS5 and JSON functions. STRICT tables are not used so that older readers can open the file.
-- Foreign keys are declared; writers SHOULD enable them with PRAGMA foreign_keys = ON.
-- JSON columns hold canonical JSON text (RFC 8785) of the corresponding container fields.

-- Runs: mirror of manifest.json runs, plus status.
CREATE TABLE run (
    run_id          TEXT PRIMARY KEY NOT NULL,
    kind            TEXT NOT NULL,
    plugin          TEXT NOT NULL,
    plugin_version  TEXT,
    tool            TEXT,
    tool_version    TEXT,
    host            TEXT,
    host_version    TEXT,
    started_utc     TEXT,
    finished_utc    TEXT,
    operator        TEXT,
    prev_hash       TEXT,
    entry_hash      TEXT NOT NULL UNIQUE,
    status          TEXT NOT NULL,            -- e.g. committed; value list not yet defined by the spec
    entry           TEXT NOT NULL CHECK (json_valid(entry))  -- the complete manifest run entry
);

-- Input files per run with size and hashes.
CREATE TABLE source (
    source_id       INTEGER PRIMARY KEY,
    run_id          TEXT NOT NULL REFERENCES run(run_id),
    name            TEXT NOT NULL,
    size            INTEGER NOT NULL CHECK (size >= 0),
    sha256          TEXT NOT NULL CHECK (length(sha256) = 64),
    md5             TEXT CHECK (md5 IS NULL OR length(md5) = 32),
    sha1            TEXT CHECK (sha1 IS NULL OR length(sha1) = 40),
    UNIQUE (run_id, sha256, name)
);

-- Devices or data sources.
CREATE TABLE device (
    device_id       TEXT PRIMARY KEY NOT NULL,
    label           TEXT,
    identifiers     TEXT CHECK (identifiers IS NULL OR json_valid(identifiers))  -- e.g. serial, IMEI, as JSON object
);

-- File content, one row per SHA-256. Location of the stored entry for one seek and one read (spec 4).
CREATE TABLE file (
    sha256          TEXT PRIMARY KEY NOT NULL CHECK (length(sha256) = 64),
    size            INTEGER NOT NULL CHECK (size >= 0),
    mime            TEXT,
    md5             TEXT CHECK (md5 IS NULL OR length(md5) = 32),
    sha1            TEXT CHECK (sha1 IS NULL OR length(sha1) = 40),
    segment         TEXT NOT NULL,            -- container path, e.g. containers/r-<run_id>-000.zip
    header_offset   INTEGER NOT NULL CHECK (header_offset >= 0),  -- offset of the local file header
    stored_length   INTEGER NOT NULL CHECK (stored_length >= 0),  -- compressed size in the ZIP
    method          INTEGER NOT NULL DEFAULT 0  -- ZIP compression method: 0 = stored, 8 = deflate
);

-- File names: one content can have many names (files.jsonl).
CREATE TABLE file_name (
    file_name_id    INTEGER PRIMARY KEY,
    sha256          TEXT NOT NULL REFERENCES file(sha256),
    run_id          TEXT NOT NULL REFERENCES run(run_id),
    original_path   TEXT,                     -- null if unknown (e.g. carved)
    name            TEXT NOT NULL,
    times           TEXT CHECK (times IS NULL OR json_valid(times)),  -- file system times as JSON array of timestamp objects
    source_sha256   TEXT,
    locator         TEXT,
    line            TEXT NOT NULL CHECK (json_valid(line)),  -- the complete files.jsonl line
    UNIQUE (sha256, run_id, original_path, name)
);

-- Duplicate groups (spec 6.4): a named, versioned rule assigns records to groups.
CREATE TABLE dup_group (
    dup_group_id    TEXT PRIMARY KEY NOT NULL,
    rule            TEXT NOT NULL,
    rule_version    TEXT NOT NULL
);

-- Records: normalized fields plus the original record.
CREATE TABLE record (
    record_id       TEXT PRIMARY KEY NOT NULL CHECK (length(record_id) = 32),
    type            TEXT NOT NULL,
    run_id          TEXT NOT NULL REFERENCES run(run_id),
    device_id       TEXT REFERENCES device(device_id),
    ts_utc          TEXT,                     -- one chosen timestamp, for sorting only (spec 6.3)
    text            TEXT,
    attrs           TEXT NOT NULL CHECK (json_valid(attrs)),
    raw             TEXT NOT NULL CHECK (json_valid(raw)),
    dup_group_id    TEXT REFERENCES dup_group(dup_group_id)
);

-- Every timestamp of a record (spec 6.3).
CREATE TABLE record_time (
    record_id       TEXT NOT NULL REFERENCES record(record_id),
    role            TEXT NOT NULL,
    raw             ANY NOT NULL,             -- as delivered, number or text
    encoding        TEXT NOT NULL,
    utc             TEXT,
    tz_assumed      TEXT,
    precision       TEXT,
    source_note     TEXT,
    PRIMARY KEY (record_id, role)
);

-- Identifiers (phone numbers, e-mail addresses, user names, handles), one row per normalized value.
CREATE TABLE identifier (
    identifier_id   INTEGER PRIMARY KEY,
    kind            TEXT NOT NULL CHECK (kind IN ('phone', 'email', 'user_id', 'handle', 'name', 'other')),
    value_norm      TEXT NOT NULL,            -- normalized value; the raw value if no normalization applies
    value_raw       TEXT NOT NULL,            -- first raw value seen; per-record raw values are in record_party
    UNIQUE (kind, value_norm)
);

-- Parties of a record: sender, recipient, participant, owner.
CREATE TABLE record_party (
    record_id       TEXT NOT NULL REFERENCES record(record_id),
    role            TEXT NOT NULL,
    identifier_id   INTEGER NOT NULL REFERENCES identifier(identifier_id),
    value_raw       TEXT NOT NULL,            -- value as delivered in this record
    display_name    TEXT,
    is_self         INTEGER CHECK (is_self IS NULL OR is_self IN (0, 1)),
    PRIMARY KEY (record_id, role, identifier_id)
);

-- Files of a record: attachments, thumbnails, the record's own media file.
CREATE TABLE record_file (
    record_id       TEXT NOT NULL REFERENCES record(record_id),
    sha256          TEXT NOT NULL REFERENCES file(sha256),
    role            TEXT NOT NULL,
    PRIMARY KEY (record_id, sha256, role)
);

-- Provenance per record (spec 6.1).
CREATE TABLE provenance (
    record_id       TEXT PRIMARY KEY NOT NULL REFERENCES record(record_id),
    source_sha256   TEXT NOT NULL CHECK (length(source_sha256) = 64),
    locator         TEXT NOT NULL,
    tool            TEXT,
    tool_version    TEXT,
    plugin          TEXT NOT NULL,
    plugin_version  TEXT NOT NULL,
    run_id          TEXT NOT NULL REFERENCES run(run_id),
    extra           TEXT CHECK (extra IS NULL OR json_valid(extra))  -- x-<producer>.<field> provenance fields
);

-- Derived results on a record or a file (derivations.jsonl).
CREATE TABLE derivation (
    derivation_id   TEXT PRIMARY KEY NOT NULL,
    run_id          TEXT NOT NULL REFERENCES run(run_id),
    target_record   TEXT REFERENCES record(record_id),
    target_file     TEXT REFERENCES file(sha256),
    kind            TEXT NOT NULL,
    model           TEXT,
    version         TEXT,
    params          TEXT CHECK (params IS NULL OR json_valid(params)),
    confidence      REAL CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    text            TEXT,                     -- result.text, also indexed in record_fts
    result          TEXT NOT NULL CHECK (json_valid(result)),  -- the complete result object, incl. result files
    CHECK ((target_record IS NULL) <> (target_file IS NULL))
);

-- Full-text search over text, normalized and raw fields, and derivation text (spec 5.3).
CREATE VIRTUAL TABLE record_fts USING fts5(
    record_id UNINDEXED,
    text,
    attrs,
    raw,
    derivations,
    tokenize = 'unicode61 remove_diacritics 2'
);

-- Required indexes (spec 5.3).
CREATE INDEX record_type_ts      ON record(type, ts_utc);
CREATE INDEX record_device_ts    ON record(device_id, ts_utc);
CREATE INDEX record_party_ident  ON record_party(identifier_id);
CREATE INDEX identifier_norm     ON identifier(value_norm);
CREATE INDEX record_file_sha256  ON record_file(sha256);

-- Additional indexes for rebuilding and lookups by run, file and target.
CREATE INDEX record_run          ON record(run_id);
CREATE INDEX record_dup_group    ON record(dup_group_id);
CREATE INDEX provenance_source   ON provenance(source_sha256);
CREATE INDEX derivation_record   ON derivation(target_record);
CREATE INDEX derivation_file     ON derivation(target_file);
