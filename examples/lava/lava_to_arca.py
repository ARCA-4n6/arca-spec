# SPDX-License-Identifier: Apache-2.0
"""Minimal LAVA (iLEAPP/ALEAPP, LAVA schema v2) -> ARCA v0.1 converter. Example only, not production code.
Maps 'sms' -> message and 'callhistory' -> call; every other table -> 'other'. Every LAVA row is kept in 'raw'."""
import datetime, hashlib, json, os, re, sqlite3, sys, uuid, zipfile, time

lava_dir, out = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(out, "containers"), exist_ok=True)
os.makedirs(os.path.join(out, "journal"), exist_ok=True)

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def uuid7():
    ms = int(time.time() * 1000)
    r = int.from_bytes(os.urandom(10), "big")
    v = (ms << 80) | (0x7 << 76) | ((r >> 64) & 0xfff) << 64 | (0b10 << 62) | (r & ((1 << 62) - 1))
    return str(uuid.UUID(int=v))

def canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
def utc(ts):
    if ts in (None, ""): return None
    return datetime.datetime.fromtimestamp(float(ts), datetime.timezone.utc).isoformat().replace("+00:00", "Z")
def norm_phone(v): return re.sub(r"[^\d+]", "", v or "")
def rec_id(src_sha, locator, typ):
    return hashlib.sha256(f"{src_sha}\x00{locator}\x00{typ}".encode()).hexdigest()[:32]

db_path = os.path.join(lava_dir, "_lava_artifacts.db")
meta = json.load(open(os.path.join(lava_dir, "_lava_data.lava")))
db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True); db.row_factory = sqlite3.Row
src_sha = sha256_file(db_path)
tool = {"name": meta["parser_info"]["leapp_name"], "version": meta["parser_info"]["leapp_version"]}
plugin = {"name": "lava-importer-example", "version": "0.0.1"}
run_id, package_id = uuid7(), uuid7()

media = {r["media_ref_id"]: dict(r) for r in db.execute("SELECT * FROM _lava_media_info")}
files, records, file_rows = {}, [], []

def add_file(ref):
    m = media.get(ref)
    if not m: return None
    p = os.path.join(lava_dir, m["extraction_path"])
    sha = sha256_file(p)
    if sha not in files:
        files[sha] = p
        file_rows.append({"sha256": sha, "size": os.path.getsize(p), "mime": m["type"],
                          "original_path": m["source_path"], "name": os.path.basename(m["source_path"])})
    return sha

def tstamp(role, v):
    return {"role": role, "raw": v, "encoding": "unix_seconds", "utc": utc(v), "tz_assumed": "UTC", "precision": "s",
            "source_note": "already converted to UTC by the LEAPP; the value stored by the app is not in LAVA"}

for cat, arts in meta["artifacts"].items():
    for art in arts:
        t = art["tablename"]
        types = {c["name"]: c["type"] for c in art.get("object_columns", [])}
        for row in db.execute(f'SELECT rowid AS _rowid, * FROM "{t}"'):
            raw = {k: row[k] for k in row.keys() if k != "_rowid"}
            loc = f"table={t};rowid={row['_rowid']}"
            prov = {"source_sha256": src_sha, "locator": loc, "tool": tool["name"], "tool_version": tool["version"],
                    "lava_artifact": art["name"], "lava_category": cat, "original_source_path": art.get("source_path")}
            conv = (art.get("data_views") or {}).get("conversation")
            if conv:
                # Generic path: the LEAPP conversation view names which column plays which role.
                col = lambda key: row[conv[key]] if conv.get(key) in row.keys() else None
                has_dir = conv.get("directionColumn") in row.keys()
                sent = has_dir and str(col("directionColumn")) == str(conv.get("directionSentValue"))
                direction = ("outgoing" if sent else "incoming") if has_dir else "unknown"
                parties = []
                if sent:
                    own = col("sentMessageLabelColumn") or conv.get("sentMessageStaticLabel")
                    if own: parties.append(("from", own, True))
                elif col("senderColumn"):
                    parties.append(("from", col("senderColumn"), None))
                tcol = conv.get("timeColumn")
                def kind_of(v):
                    v = str(v)
                    if "@" in v: return "email"
                    if re.fullmatch(r"\+?[\d\s()./-]{5,}", v): return "phone"
                    return "handle"
                rec = {"type": "message",
                       "times": [tstamp("message", row[tcol])] if tcol in row.keys() and row[tcol] not in (None, "") else [],
                       "parties": [{"role": r, "kind": kind_of(v), "value": str(v),
                                    "value_norm": norm_phone(str(v)) if kind_of(v) == "phone" else str(v).lower(), "is_self": me}
                                   for r, v, me in parties],
                       "text": col("textColumn"),
                       "attrs": {"direction": direction,
                                 "thread": {"id": str(col("conversationDiscriminatorColumn")), "label": col("conversationLabelColumn"), "is_group": None},
                                 "source_artifact": art["name"]}}
                refs = col("mediaColumn")
                refs = json.loads(refs) if isinstance(refs, str) and refs.startswith("[") else ([refs] if refs else [])
                rec["files"] = [{"sha256": sh, "role": "attachment"} for sh in (add_file(r) for r in refs) if sh]
            elif t == "callhistory":
                rec = {"type": "call", "times": [tstamp("start", row["starting_timestamp"]), tstamp("end", row["ending_timestamp"])],
                       "parties": [{"role": "to" if row["call_direction"] == "Outgoing" else "from", "kind": "phone",
                                    "value": row["phone_number"], "value_norm": norm_phone(row["phone_number"])}],
                       "text": None, "attrs": {"direction": (row["call_direction"] or "").lower(), "call_type": row["call_type"],
                       "duration": row["call_duration"]}, "files": []}
            else:
                rec = {"type": "other", "times": [tstamp(k, row[k]) for k, v in types.items() if v == "datetime" and row[k] not in (None, "")],
                       "parties": [], "text": None, "attrs": {"lava_table": t}, "files": []}
            rec.update({"record_id": rec_id(src_sha, loc, rec["type"]), "locator": loc, "provenance": prov, "raw": raw})
            records.append(rec)

# container (ZIP64, files stored, metadata deflated)
seg = f"containers/r-{run_id[:8]}-000.zip"
part = os.path.join(out, seg + ".partial")
run_entry = {"run_id": run_id, "kind": "import", "plugin": plugin, "tool": tool,
             "inputs": [{"name": "_lava_artifacts.db", "size": os.path.getsize(db_path), "sha256": src_sha, "md5": None, "sha1": None}],
             "counts": {"records": len(records), "files": len(files), "rejected": 0}}
with zipfile.ZipFile(part, "w", allowZip64=True) as z:
    z.writestr("run.json", json.dumps(run_entry, indent=2), zipfile.ZIP_DEFLATED)
    z.writestr("records.jsonl", "\n".join(canon(r) for r in records) + "\n", zipfile.ZIP_DEFLATED)
    z.writestr("files.jsonl", "\n".join(canon(f) for f in file_rows) + "\n", zipfile.ZIP_DEFLATED)
    for sha, p in files.items(): z.write(p, f"files/{sha}", zipfile.ZIP_STORED)
    z.writestr("log.jsonl", canon({"ts_utc": utc(time.time()), "level": "info", "msg": "example run"}) + "\n", zipfile.ZIP_DEFLATED)
os.replace(part, os.path.join(out, seg))

# index database (subset of ARCA 5.1)
idx = sqlite3.connect(os.path.join(out, "index.sqlite"))
idx.executescript("""
CREATE TABLE run(run_id TEXT PRIMARY KEY, kind TEXT, plugin TEXT, plugin_version TEXT, tool TEXT, tool_version TEXT, status TEXT);
CREATE TABLE file(sha256 TEXT PRIMARY KEY, size INTEGER, mime TEXT, segment TEXT, header_offset INTEGER, stored_length INTEGER);
CREATE TABLE file_name(sha256 TEXT, run_id TEXT, original_path TEXT, name TEXT);
CREATE TABLE record(record_id TEXT PRIMARY KEY, type TEXT, run_id TEXT, device_id TEXT, ts_utc TEXT, text TEXT, attrs TEXT, raw TEXT, dup_group_id TEXT);
CREATE TABLE record_time(record_id TEXT, role TEXT, raw TEXT, encoding TEXT, utc TEXT, tz_assumed TEXT, precision TEXT, source_note TEXT);
CREATE TABLE identifier(identifier_id INTEGER PRIMARY KEY, kind TEXT, value_raw TEXT, value_norm TEXT, UNIQUE(kind, value_norm));
CREATE TABLE record_party(record_id TEXT, role TEXT, identifier_id INTEGER);
CREATE TABLE record_file(record_id TEXT, sha256 TEXT, role TEXT);
CREATE TABLE provenance(record_id TEXT PRIMARY KEY, source_sha256 TEXT, locator TEXT, tool TEXT, tool_version TEXT, plugin TEXT, plugin_version TEXT, run_id TEXT, extra TEXT);
CREATE VIRTUAL TABLE record_fts USING fts5(record_id UNINDEXED, text, attrs, raw, tokenize='unicode61 remove_diacritics 2');
CREATE INDEX i_rec_type_ts ON record(type, ts_utc); CREATE INDEX i_party ON record_party(identifier_id);
CREATE INDEX i_ident ON identifier(value_norm); CREATE INDEX i_rfile ON record_file(sha256);
""")
idx.execute("INSERT INTO run VALUES (?,?,?,?,?,?,?)", (run_id, "import", plugin["name"], plugin["version"], tool["name"], tool["version"], "committed"))
with zipfile.ZipFile(os.path.join(out, seg)) as z:
    for info in z.infolist():
        if info.filename.startswith("files/"):
            sha = info.filename[6:]
            fr = next(f for f in file_rows if f["sha256"] == sha)
            idx.execute("INSERT INTO file VALUES (?,?,?,?,?,?)", (sha, fr["size"], fr["mime"], seg, info.header_offset, info.compress_size))
            idx.execute("INSERT INTO file_name VALUES (?,?,?,?)", (sha, run_id, fr["original_path"], fr["name"]))
for r in records:
    first = next((t["utc"] for t in r["times"] if t["utc"]), None)
    idx.execute("INSERT INTO record VALUES (?,?,?,?,?,?,?,?,?)", (r["record_id"], r["type"], run_id, "dev-01", first, r["text"], canon(r["attrs"]), canon(r["raw"]), None))
    for t in r["times"]:
        idx.execute("INSERT INTO record_time VALUES (?,?,?,?,?,?,?,?)", (r["record_id"], t["role"], str(t["raw"]), t["encoding"], t["utc"], t["tz_assumed"], t["precision"], t["source_note"]))
    for p in r["parties"]:
        p.setdefault("value_norm", p["value"])
        idx.execute("INSERT OR IGNORE INTO identifier(kind, value_raw, value_norm) VALUES (?,?,?)", (p["kind"], p["value"], p["value_norm"]))
        iid = idx.execute("SELECT identifier_id FROM identifier WHERE kind=? AND value_norm=?", (p["kind"], p["value_norm"])).fetchone()[0]
        idx.execute("INSERT INTO record_party VALUES (?,?,?)", (r["record_id"], p["role"], iid))
    for f in r["files"]:
        idx.execute("INSERT INTO record_file VALUES (?,?,?)", (r["record_id"], f["sha256"], f["role"]))
    pv = r["provenance"]
    idx.execute("INSERT INTO provenance VALUES (?,?,?,?,?,?,?,?,?)", (r["record_id"], pv["source_sha256"], pv["locator"], pv["tool"], pv["tool_version"],
                plugin["name"], plugin["version"], run_id, canon({k: pv[k] for k in ("lava_artifact", "lava_category", "original_source_path")})))
    idx.execute("INSERT INTO record_fts VALUES (?,?,?,?)", (r["record_id"], r["text"] or "", canon(r["attrs"]), canon(r["raw"])))
idx.commit(); idx.close()

# manifest with hash chain
run_entry.update({"started_utc": None, "finished_utc": utc(time.time()), "operator": "example",
                  "containers": [{"name": seg, "size": os.path.getsize(os.path.join(out, seg)), "sha256": sha256_file(os.path.join(out, seg))}],
                  "prev_hash": None})
run_entry["entry_hash"] = hashlib.sha256(canon(run_entry).encode()).hexdigest()
manifest = {"format": "arca", "format_version": "0.1", "package_id": package_id, "title": "Synthetic LAVA example",
            "created_utc": utc(time.time()), "origin": None, "runs": [run_entry], "signatures": []}
json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=2)
print(f"{len(records)} records, {len(files)} files -> {out}")
