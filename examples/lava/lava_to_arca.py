# SPDX-License-Identifier: Apache-2.0
"""LAVA (iLEAPP/ALEAPP, LAVA schema v2) -> ARCA v0.1 package. Example code, not production code.

Usage: python lava_to_arca.py <lava folder> <output>.arca

Plays both roles of spec section 8: the importer (reads LAVA, produces records and files) and the host (adds
record ids and provenance, validates every record, writes the container, index.sqlite and manifest.json).
At the end it validates its own output with the reference validator (tools/arca_validate) in full mode and
exits 1 if the package is invalid.

Mapping:
- Artifacts with a conversation view (data_views.conversation) -> message, mapped by the roles the view names.
  Rows that belong to the same message are merged by the artifact's message id column (MESSAGE_ID_COLUMN),
  e.g. iLEAPP SMS writes one row per attachment.
- callhistory -> call. Every other table -> other. Every LAVA row is kept in raw.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from arca_validate import validate  # noqa: E402
from arca_validate.jcs import canonicalize, sha256_hex  # noqa: E402
from arca_validate.schemas import SchemaSet  # noqa: E402

PLUGIN = {"name": "lava-importer-example", "version": "1.0.0"}  # 1.0.0: locator scheme changed for merged messages
HOST = {"name": "lava_to_arca.py (example host)", "version": "1.0.0"}
DEVICE = ("dev-01", "Synthetic device")
SCHEMAS = ROOT / "schemas" / "0.1"
# Artifact-specific refinement of the generic conversation mapping: column that identifies one message.
# iLEAPP SMS: one row per attachment, rows of one message share 'Message GUID' (column message_guid).
MESSAGE_ID_COLUMN = {"sms": "message_guid"}


def canon(obj) -> str:
    return canonicalize(obj).decode("utf-8")


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def uuid7() -> str:
    ms = int(time.time() * 1000)
    rand = int.from_bytes(os.urandom(10), "big")
    value = (ms << 80) | (0x7 << 76) | (((rand >> 64) & 0xFFF) << 64) | (0b10 << 62) | (rand & ((1 << 62) - 1))
    return str(uuid.UUID(int=value))


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def utc(seconds) -> str | None:
    if seconds in (None, ""):
        return None
    return datetime.datetime.fromtimestamp(float(seconds), datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def tstamp(role: str, value) -> dict:
    return {"role": role, "raw": value, "encoding": "unix_seconds", "utc": utc(value), "tz_assumed": "UTC",
            "precision": "s", "source_note": "already converted to UTC by the LEAPP; the value stored by the app is not in LAVA"}


def kind_of(value: str) -> str:
    if "@" in value:
        return "email"
    if re.fullmatch(r"\+?[\d\s()./-]{5,}", value):
        return "phone"
    return "handle"


def party(role: str, value, is_self=None) -> dict:
    value = str(value)
    kind = kind_of(value)
    norm = re.sub(r"[^\d+]", "", value) if kind == "phone" else value.lower()
    return {"role": role, "kind": kind, "value": value, "value_norm": norm, "is_self": is_self}


def duration_seconds(text) -> float | None:
    """'HH:MM:SS' as shown by iLEAPP call history -> seconds; None if it does not have that form."""
    m = re.fullmatch(r"(\d+):(\d{2}):(\d{2})", str(text or ""))
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) if m else None


def record_id(source_sha256: str, locator: str, rtype: str) -> str:
    return hashlib.sha256(f"{source_sha256}\x00{locator}\x00{rtype}".encode("utf-8")).hexdigest()[:32]


class Importer:
    """Reads a LAVA folder and produces records, files and file names (the plugin part)."""

    def __init__(self, lava_dir: Path):
        self.dir = lava_dir
        self.db_path = lava_dir / "_lava_artifacts.db"
        self.meta = json.loads((lava_dir / "_lava_data.lava").read_text(encoding="utf-8"))
        self.db = sqlite3.connect(f"{self.db_path.resolve().as_uri()}?mode=ro", uri=True)
        self.db.row_factory = sqlite3.Row
        info = self.meta["parser_info"]
        self.tool = {"name": info["leapp_name"], "version": info["leapp_version"]}
        self.media = {r["media_ref_id"]: dict(r) for r in self.db.execute("SELECT * FROM _lava_media_info")}
        self.files: dict[str, Path] = {}          # sha256 -> path in the LAVA folder
        self.file_lines: dict[tuple, dict] = {}   # (sha256, original path) -> files.jsonl line
        self.log: list[tuple[str, str]] = []

    def add_file(self, ref) -> str | None:
        m = self.media.get(ref)
        if not m:
            self.log.append(("warning", f"media reference {ref} not found in _lava_media_info"))
            return None
        path = self.dir / m["extraction_path"]
        if not path.is_file():
            self.log.append(("warning", f"media file {m['extraction_path']} missing"))
            return None
        sha = sha256_file(path)
        self.files.setdefault(sha, path)
        self.file_lines.setdefault((sha, m["source_path"]), {
            "sha256": sha, "size": path.stat().st_size, "name": os.path.basename(m["source_path"] or m["extraction_path"]),
            "original_path": m["source_path"], "mime": m["type"], "locator": f"media_ref={ref}"})
        return sha

    def records(self):
        """Yield (record without host fields, x-lava provenance fields)."""
        for category, artifacts in self.meta["artifacts"].items():
            for art in artifacts:
                table = art["tablename"]
                prov = {"x-lava.artifact": art["name"], "x-lava.category": category,
                        "x-lava.source_path": art.get("source_path")}
                rows = list(self.db.execute(f'SELECT rowid AS _rowid, * FROM "{table}"'))
                conv = (art.get("data_views") or {}).get("conversation")
                if conv:
                    for group in self.group_messages(table, rows):
                        yield self.message(table, art, conv, group), prov
                elif table == "callhistory":
                    for row in rows:
                        yield self.call(table, row), prov
                else:
                    types = {c["name"]: c["type"] for c in art.get("object_columns", [])}
                    for row in rows:
                        yield self.other(table, row, types), prov

    @staticmethod
    def raw(row) -> dict:
        return {k: row[k] for k in row.keys() if k != "_rowid"}

    def group_messages(self, table: str, rows: list) -> list[list]:
        """Rows of one message, in table order. Without a message id column every row is its own message."""
        id_col = MESSAGE_ID_COLUMN.get(table)
        groups: dict = {}
        for row in rows:
            key = row[id_col] if id_col and id_col in row.keys() and row[id_col] not in (None, "") else ("rowid", row["_rowid"])
            groups.setdefault(key, []).append(row)
        return list(groups.values())

    def message(self, table: str, art: dict, conv: dict, group: list) -> dict:
        row = group[0]
        col = lambda key, r=row: r[conv[key]] if conv.get(key) in r.keys() else None
        has_dir = conv.get("directionColumn") in row.keys()
        sent = has_dir and str(col("directionColumn")) == str(conv.get("directionSentValue"))
        direction = ("outgoing" if sent else "incoming") if has_dir else "unknown"
        parties = []
        if sent:
            own = col("sentMessageLabelColumn") or conv.get("sentMessageStaticLabel")
            if own:
                parties.append(party("from", own, True))
        elif col("senderColumn"):
            parties.append(party("from", col("senderColumn")))
        tcol = conv.get("timeColumn")
        times = [tstamp("message", row[tcol])] if tcol in row.keys() and row[tcol] not in (None, "") else []
        files, seen = [], set()
        for r in group:  # every row of the message may carry one attachment
            refs = col("mediaColumn", r)
            refs = json.loads(refs) if isinstance(refs, str) and refs.startswith("[") else ([refs] if refs else [])
            for ref in refs:
                sha = self.add_file(ref)
                if sha and sha not in seen:
                    seen.add(sha)
                    files.append({"sha256": sha, "role": "attachment"})
        thread_id = col("conversationDiscriminatorColumn")
        attrs = {"direction": direction, "source_artifact": art["name"],
                 "thread": {"id": str(thread_id), "label": col("conversationLabelColumn"), "is_group": None}
                 if thread_id not in (None, "") else None}
        id_col = MESSAGE_ID_COLUMN.get(table)
        if len(group) > 1 or (id_col and id_col in row.keys() and row[id_col]):
            attrs["source_message_id"] = str(row[id_col])
            locator = f"table={table};{id_col}={row[id_col]}"
            raw = {"lava_rows": [dict(self.raw(r), _rowid=r["_rowid"]) for r in group]}
        else:
            locator = f"table={table};rowid={row['_rowid']}"
            raw = self.raw(row)
        return {"type": "message", "locator": locator, "times": times, "parties": parties,
                "text": col("textColumn"), "files": files, "attrs": attrs, "raw": raw}

    def call(self, table: str, row) -> dict:
        direction = (row["call_direction"] or "").lower()
        direction = direction if direction in ("incoming", "outgoing") else "unknown"
        role = {"outgoing": "to", "incoming": "from"}.get(direction, "participant")
        times = [tstamp(r, row[c]) for r, c in (("start", "starting_timestamp"), ("end", "ending_timestamp"))
                 if row[c] not in (None, "")]
        return {"type": "call", "locator": f"table={table};rowid={row['_rowid']}", "times": times,
                "parties": [party(role, row["phone_number"])] if row["phone_number"] else [], "text": None, "files": [],
                "attrs": {"direction": direction, "duration_s": duration_seconds(row["call_duration"]),
                          "source_artifact": "Call History", "x-lava.call_type": row["call_type"],
                          "x-lava.answered": row["answered"]},
                "raw": self.raw(row)}

    def other(self, table: str, row, types: dict) -> dict:
        times = [tstamp(c, row[c]) for c, t in types.items() if t == "datetime" and c in row.keys() and row[c] not in (None, "")]
        return {"type": "other", "locator": f"table={table};rowid={row['_rowid']}", "times": times, "parties": [],
                "text": None, "files": [], "attrs": {"lava_table": table}, "raw": self.raw(row)}


def write_package(imp: Importer, out: Path) -> None:
    """The host part: host fields, validation, container, index, manifest."""
    schemas = SchemaSet(SCHEMAS)
    run_id, package_id = uuid7(), uuid7()
    started = utc_now()
    src_sha = sha256_file(imp.db_path)
    records, rejected = [], []
    for n, (rec, prov) in enumerate(imp.records(), 1):
        rec["record_id"] = record_id(src_sha, rec["locator"], rec["type"])
        rec["run_id"] = run_id
        rec["provenance"] = {"source_sha256": src_sha, "locator": rec["locator"], "tool": imp.tool["name"],
                             "tool_version": imp.tool["version"], "plugin": PLUGIN["name"],
                             "plugin_version": PLUGIN["version"], "run_id": run_id, **prov}
        errors = schemas.errors(schemas.record_types[rec["type"]], rec) + schemas.host_field_errors(rec)
        if errors:  # spec 8.5: invalid lines go to rejected.jsonl with the reason, never dropped silently
            rejected.append({"file": "records.jsonl", "line_number": n, "line": canon(rec), "reason": "; ".join(errors)})
        else:
            records.append(rec)
    file_lines = [dict(line, run_id=run_id) for line in imp.file_lines.values()
                  if line["sha256"] in imp.files]
    entry = {"run_id": run_id, "kind": "import", "plugin": PLUGIN, "tool": imp.tool, "host": HOST,
             "started_utc": started, "finished_utc": None, "operator": "example",
             "inputs": [{"name": imp.db_path.name, "size": imp.db_path.stat().st_size, "sha256": src_sha,
                         "md5": None, "sha1": None}],
             "counts": {"records": len(records), "files": len(imp.files), "rejected": len(rejected)}, "prev_hash": None}
    log = [{"ts_utc": started, "level": "info", "msg": f"reading {imp.dir.name}", "progress": 0}]
    log += [{"ts_utc": utc_now(), "level": lvl, "msg": msg, "progress": None} for lvl, msg in imp.log]
    log += [{"ts_utc": utc_now(), "level": "warning", "msg": f"rejected line {r['line_number']}: {r['reason'][:200]}",
             "progress": None} for r in rejected]
    entry["finished_utc"] = utc_now()
    log.append({"ts_utc": entry["finished_utc"], "level": "info",
                "msg": f"{len(records)} records, {len(imp.files)} files, {len(rejected)} rejected", "progress": 1})

    (out / "containers").mkdir(parents=True, exist_ok=False)
    seg = f"containers/r-{run_id}-000.zip"
    partial = out / (seg + ".partial")
    with zipfile.ZipFile(partial, "w", allowZip64=True) as z:  # spec 4: written as .partial, renamed when complete
        for sha, path in imp.files.items():
            z.write(path, f"files/{sha}", zipfile.ZIP_STORED)
        z.writestr("run.json", canon(entry), zipfile.ZIP_DEFLATED)
        z.writestr("records.jsonl", "".join(canon(r) + "\n" for r in records), zipfile.ZIP_DEFLATED)
        if file_lines:
            z.writestr("files.jsonl", "".join(canon(x) + "\n" for x in file_lines), zipfile.ZIP_DEFLATED)
        if rejected:
            z.writestr("rejected.jsonl", "".join(canon(x) + "\n" for x in rejected), zipfile.ZIP_DEFLATED)
        z.writestr("log.jsonl", "".join(canon(x) + "\n" for x in log), zipfile.ZIP_DEFLATED)
    os.replace(partial, out / seg)
    entry["containers"] = [{"name": seg, "size": (out / seg).stat().st_size, "sha256": sha256_file(out / seg)}]
    entry["entry_hash"] = sha256_hex(entry)  # RFC 8785 canonical JSON of the entry without entry_hash
    write_index(out, entry, records, file_lines, src_sha)
    manifest = {"format": "arca", "format_version": "0.1", "package_id": package_id, "title": "Synthetic LAVA example",
                "created_utc": started, "origin": None, "runs": [entry], "signatures": []}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(records)} records, {len(imp.files)} files, {len(rejected)} rejected -> {out}")


def write_index(out: Path, entry: dict, records: list, file_lines: list, src_sha: str) -> None:
    con = sqlite3.connect(out / "index.sqlite")
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((SCHEMAS / "index.sql").read_text(encoding="utf-8"))
    run_id, seg = entry["run_id"], entry["containers"][0]["name"]
    con.execute("INSERT INTO run VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, entry["kind"], PLUGIN["name"], PLUGIN["version"], entry["tool"]["name"], entry["tool"]["version"],
                 HOST["name"], HOST["version"], entry["started_utc"], entry["finished_utc"], entry["operator"],
                 entry["prev_hash"], entry["entry_hash"], "committed", canon(entry)))
    for inp in entry["inputs"]:
        con.execute("INSERT INTO source(run_id, name, size, sha256) VALUES (?,?,?,?)",
                    (run_id, inp["name"], inp["size"], inp["sha256"]))
    con.execute("INSERT INTO device VALUES (?, ?, NULL)", DEVICE)
    mime = {x["sha256"]: x["mime"] for x in file_lines}
    with zipfile.ZipFile(out / seg) as z:  # location of every stored file for direct access (spec 4, rule 4)
        for info in z.infolist():
            if info.filename.startswith("files/"):
                sha = info.filename[6:]
                con.execute("INSERT INTO file(sha256, size, mime, segment, header_offset, stored_length, method) "
                            "VALUES (?,?,?,?,?,?,?)", (sha, info.file_size, mime.get(sha), seg, info.header_offset,
                                                       info.compress_size, info.compress_type))
    for x in file_lines:
        con.execute("INSERT INTO file_name(sha256, run_id, original_path, name, source_sha256, locator, line) "
                    "VALUES (?,?,?,?,?,?,?)", (x["sha256"], run_id, x["original_path"], x["name"], src_sha,
                                               x["locator"], canon(x)))
    for r in records:
        first = next((t["utc"] for t in r["times"] if t["utc"]), None)
        con.execute("INSERT INTO record VALUES (?,?,?,?,?,?,?,?,?)", (r["record_id"], r["type"], run_id, DEVICE[0], first,
                    r["text"], canon(r["attrs"]), canon(r["raw"]), None))
        for t in r["times"]:
            con.execute("INSERT OR IGNORE INTO record_time VALUES (?,?,?,?,?,?,?,?)", (r["record_id"], t["role"],
                        t["raw"], t["encoding"], t["utc"], t["tz_assumed"], t["precision"], t["source_note"]))
        for p in r["parties"]:
            con.execute("INSERT OR IGNORE INTO identifier(kind, value_norm, value_raw) VALUES (?,?,?)",
                        (p["kind"], p["value_norm"], p["value"]))
            iid = con.execute("SELECT identifier_id FROM identifier WHERE kind=? AND value_norm=?",
                              (p["kind"], p["value_norm"])).fetchone()[0]
            is_self = None if p["is_self"] is None else int(p["is_self"])
            con.execute("INSERT OR IGNORE INTO record_party VALUES (?,?,?,?,?,?)",
                        (r["record_id"], p["role"], iid, p["value"], None, is_self))
        for f in r["files"]:
            con.execute("INSERT OR IGNORE INTO record_file VALUES (?,?,?)", (r["record_id"], f["sha256"], f["role"]))
        pv = r["provenance"]
        extra = {k: v for k, v in pv.items() if k.startswith("x-")}
        con.execute("INSERT INTO provenance VALUES (?,?,?,?,?,?,?,?,?)", (r["record_id"], pv["source_sha256"],
                    pv["locator"], pv["tool"], pv["tool_version"], pv["plugin"], pv["plugin_version"], run_id,
                    canon(extra) if extra else None))
        con.execute("INSERT INTO record_fts VALUES (?,?,?,?,?)",
                    (r["record_id"], r["text"] or "", canon(r["attrs"]), canon(r["raw"]), ""))
    con.commit()
    con.close()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    lava_dir, out = Path(argv[0]), Path(argv[1])
    if out.exists():
        print(f"{out} already exists; choose a new output folder", file=sys.stderr)
        return 2
    write_package(Importer(lava_dir), out)
    report = validate(out, full=True)  # the example checks its own output with the reference validator
    print(report.to_text())
    return 0 if report.valid else 1


if __name__ == "__main__":
    sys.exit(main())
