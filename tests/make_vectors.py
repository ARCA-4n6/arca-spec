# SPDX-License-Identifier: Apache-2.0
"""Generate the ARCA test vectors in tests/vectors/.

Usage:
    python tests/make_vectors.py            (re)write tests/vectors/
    python tests/make_vectors.py --check    exit 1 if tests/vectors/ differs from a fresh build

Every vector is a small synthetic package <name>.arca plus <name>.expected.json with the result the reference
validator must give in quick and in full mode. Defects are introduced here, never by editing files by hand.
The expected results are declared below, independently of the validator.

All data is synthetic: phone numbers use +999, e-mail addresses example.invalid.
Output is deterministic (fixed ids, times and ZIP metadata). Deflate output can differ between zlib builds, so
--check compares entry content, CRCs and sizes, not the compressed bytes and the hashes that depend on them.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sqlite3
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from arca_validate.jcs import canonicalize, sha256_hex  # noqa: E402

OUT = ROOT / "tests" / "vectors"
DDL = ROOT / "schemas" / "0.1" / "index.sql"
ZIP_TIME = (2026, 12, 20, 0, 0, 0)
PACKAGE_ID = "0193f4b2-6c1e-7a3d-9f20-5b8e2c1d4a77"
RUN_IDS = ["0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e", "0193f4b4-1b22-7d53-9e6f-2a3b4c5d6e7f",
           "0193f4b5-2c33-7e64-8f70-3b4c5d6e7f80"]
PLUGIN = {"name": "example-importer", "version": "0.1.0"}
TOOL = {"name": "ExampleTool", "version": "1.0"}
HOST = {"name": "arca-test-vectors", "version": "0.1.0"}
DEVICE = {"device_id": "dev-01", "label": "Synthetic phone", "identifiers": {"serial": "SYNTHETIC-0001"},
          "evidence_ref": "SYNTHETIC-EXHIBIT-01"}
SIM = {"device_id": "dev-01-sim", "label": "Synthetic SIM card", "identifiers": {"iccid": "SYNTHETIC-ICCID-0001"},
       "evidence_ref": "SYNTHETIC-EXHIBIT-01.1", "parent_device_id": "dev-01"}


def canon(obj) -> str:
    return canonicalize(obj).decode("utf-8")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record_id(source_sha256: str, locator: str, rtype: str) -> str:
    return sha256(f"{source_sha256}\x00{locator}\x00{rtype}".encode("utf-8"))[:32]


# ---------------------------------------------------------------------------------------------- synthetic content
IMG = b"\x89PNG\r\n\x1a\n" + b"synthetic image, not a real PNG body" * 4
JPG = b"\xff\xd8\xff\xe0" + b"synthetic photo, not a real JPEG body" * 4
INPUT_A = b"synthetic input export.db, run A"
INPUT_B = b"synthetic input history.db, run B"
INPUT_C = b"synthetic input extra.db, run C"
PHONE_A, PHONE_B = "+999 0000001", "+999 0000002"


def ts(role: str, raw, encoding: str = "unix_seconds", utc: str | None = "2023-11-14T22:13:20Z"):
    return {"role": role, "raw": raw, "encoding": encoding, "utc": utc, "tz_assumed": "UTC", "precision": "s",
            "source_note": None}


def phone(role: str, value: str, is_self=None):
    return {"role": role, "kind": "phone", "value": value, "value_norm": value.replace(" ", ""), "is_self": is_self}


def rec(rtype: str, locator: str, times=(), parties=(), text=None, files=(), attrs=None, raw=None):
    return {"type": rtype, "locator": locator, "times": list(times), "parties": list(parties), "text": text,
            "files": list(files), "attrs": attrs or {}, "raw": raw or {"locator": locator}}


def message(rowid: int, text: str = "Synthetic hello", direction: str = "incoming", files=()):
    return rec("message", f"table=sms;rowid={rowid}", [ts("message", 1700000000 + rowid)],
               [phone("from", PHONE_A, None if direction == "incoming" else True)], text, files,
               {"direction": direction, "service": "sms", "thread": {"id": "1", "label": PHONE_A, "is_group": False}},
               {"rowid": rowid, "text": text})


def all_types_records() -> list[dict]:
    """One record of every core record type, all valid."""
    return [
        message(1, files=[{"sha256": sha256(IMG), "role": "attachment"}]),
        message(2, "Synthetic reply", "outgoing"),
        rec("call", "table=calls;rowid=1", [ts("start", 1700000300), ts("end", 1700000360)], [phone("to", PHONE_B)],
            attrs={"direction": "outgoing", "duration_s": 60, "status": "answered"}),
        rec("contact", "table=contacts;rowid=1", parties=[phone("contact", PHONE_B)],
            attrs={"name": "Synthetic Person", "organization": "Example Org"}),
        rec("location", "table=locations;rowid=1", [ts("recorded", 1700000400)],
            attrs={"latitude": 0.5, "longitude": -0.25, "accuracy_m": 10, "fix_source": "gps"}),
        rec("media", "table=photos;rowid=1", [ts("captured", 1700000500)], files=[{"sha256": sha256(JPG), "role": "self"}],
            attrs={"media_kind": "image", "mime": "image/jpeg", "width": 4, "height": 4}),
        rec("web_visit", "table=visits;rowid=1", [ts("visited", 1700000600)], text=None,
            attrs={"url": "https://example.invalid/page", "scope": "visit", "title": "Example page", "browser": "ExampleBrowser"}),
        rec("app_usage", "table=usage;rowid=1", [ts("start", 1700000700), ts("end", 1700000760)],
            attrs={"app": "invalid.example.app", "activity": "in_focus", "duration_s": 60}),
        rec("log_entry", "file=system.log;line=1", [ts("logged", 1700000800)], text="Synthetic service started",
            attrs={"log_format": "syslog", "level": "info", "level_as_stored": "info", "provider": "exampled",
                   "process": {"pid": 42, "tid": None, "name": "exampled", "path": None}}),
        rec("event", "table=power;rowid=1", [ts("occurred", 1700000900)],
            attrs={"category": "power", "subject": "battery", "value": 80}),
        rec("finding", "rule=keyword;hit=1", text="Keyword 'synthetic' found",
            attrs={"category": "keyword", "value": "synthetic", "rule": "keyword-list", "rule_version": "1"}),
        rec("other", "table=misc;rowid=1", [ts("x-modified", 1700001000)], attrs={"table": "misc"}),
    ]


def incomplete_records() -> list[dict]:
    """Items as real sources hold them: something is missing, the type stays."""
    empty = message(1, None)
    empty["times"], empty["attrs"]["thread"] = [], None
    missing = dict(message(2, None), missing_files=[
        {"role": "attachment", "reason": "not_in_source", "name": "synthetic.jpg", "mime": "image/jpeg", "size": 1234},
        {"role": "attachment", "reason": "remote_only", "url": "https://example.invalid/synthetic.mp4"}])
    return [
        empty, missing,
        rec("call", "table=calls;rowid=1", [ts("start", 1700000300)], attrs={"direction": "incoming"}),
        rec("call", "table=calls;rowid=2", parties=[phone("to", PHONE_B)], attrs={"direction": "outgoing"}),
        rec("contact", "table=contacts;rowid=1", attrs={"organization": "Example Org"}),
        rec("location", "table=places;rowid=1", attrs={"latitude": 0.5, "longitude": -0.25, "label": "Synthetic place"}),
    ]


# ---------------------------------------------------------------------------------------------- package model
@dataclass
class Run:
    run_id: str
    input_name: str
    input_bytes: bytes
    records: list[dict] = field(default_factory=list)
    files: dict[str, tuple[bytes, str, str]] = field(default_factory=dict)  # sha256 -> (content, name, mime)
    names_only: list[tuple[str, int, str, str]] = field(default_factory=list)  # names of files stored in earlier runs
    derivations: list[dict] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    prev_hash_override: str | None = None
    entry_hash_override: str | None = None
    zip_patch: Callable[[Path], None] | None = None       # applied before hashing (writer error)
    after_seal: Callable[[Path], None] | None = None      # applied after hashing (tampering)
    devices: list[dict] = field(default_factory=lambda: [DEVICE])
    selection: dict | None = None                         # partial import

    @property
    def source_sha256(self) -> str:
        return sha256(self.input_bytes)


@dataclass
class Vector:
    name: str
    description: str
    runs: list[Run]
    quick: tuple[bool, set[str]]
    full: tuple[bool, set[str]] | None = None             # None: same as quick
    warnings: set[str] = field(default_factory=set)
    journal: bool = True
    journal_tamper: bool = False
    manifest_patch: Callable[[dict], None] | None = None  # applied after everything
    drop_run: int | None = None                           # remove this run from the manifest after building
    index: bool = True                                    # write the optional position index
    index_skip_files: bool = False
    index_patch: Callable[[sqlite3.Connection], None] | None = None  # applied to the finished index
    record_patch: Callable[[list[dict]], None] | None = None  # applied to the host-completed records of the last run


def zipinfo(name: str, method: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
    info.compress_type = method
    info.create_system = 3
    info.external_attr = 0o644 << 16
    return info


def complete_record(run: Run, r: dict) -> dict:
    r = copy.deepcopy(r)
    r["record_id"] = record_id(run.source_sha256, r["locator"], r["type"])
    r["run_id"] = run.run_id
    r["provenance"] = {"source_sha256": run.source_sha256, "locator": r["locator"], "tool": TOOL["name"],
                       "tool_version": TOOL["version"], "plugin": PLUGIN["name"], "plugin_version": PLUGIN["version"],
                       "run_id": run.run_id}
    return r


def file_line(run: Run, sha: str, size: int, name: str, mime: str) -> dict:
    return {"sha256": sha, "size": size, "name": name, "original_path": f"private/var/mobile/Media/{name}",
            "mime": mime, "times": [ts("modified", 1700000000)], "locator": f"path=private/var/mobile/Media/{name}",
            "run_id": run.run_id}


def build(vec: Vector, out_dir: Path) -> None:
    pkg = out_dir / f"{vec.name}.arca"
    shutil.rmtree(pkg, ignore_errors=True)
    (pkg / "containers").mkdir(parents=True)
    entries, prev = [], None
    stored_files: list[tuple[str, int, str, int, int, int]] = []  # sha, size, segment, offset, stored_length, method
    all_records: list[tuple[Run, dict]] = []
    all_lines: list[tuple[Run, dict]] = []
    all_derivations: list[tuple[Run, int, dict]] = []
    for i, run in enumerate(vec.runs):
        records = [complete_record(run, r) for r in run.records]
        if vec.record_patch and i == len(vec.runs) - 1:
            vec.record_patch(records)
        lines = [file_line(run, sha, len(c), n, m) for sha, (c, n, m) in run.files.items()]
        lines += [file_line(run, sha, size, n, m) for sha, size, n, m in run.names_only]
        entry = {"run_id": run.run_id, "kind": "import", "plugin": PLUGIN, "tool": TOOL, "host": HOST,
                 "started_utc": f"2026-12-20T17:0{i}:00Z", "finished_utc": f"2026-12-20T17:0{i}:30Z",
                 "operator": "analyst01", "devices": run.devices,
                 "inputs": [{"name": run.input_name, "size": len(run.input_bytes), "sha256": run.source_sha256,
                             "md5": None, "sha1": None}],
                 "counts": {"records": len(records), "files": len(run.files), "rejected": len(run.rejected)},
                 "prev_hash": run.prev_hash_override if run.prev_hash_override is not None else prev}
        if run.derivations:
            entry["counts"]["derivations"] = len(run.derivations)
        if run.selection:
            entry["selection"] = run.selection
        seg = f"containers/r-{run.run_id}-000.zip"
        path = pkg / seg
        with zipfile.ZipFile(path, "w", allowZip64=True) as z:
            # Stored files first: their offsets then do not depend on the deflate output of other entries.
            for sha, (content, _n, _m) in run.files.items():
                z.writestr(zipinfo(f"files/{sha}", zipfile.ZIP_STORED), content)
            z.writestr(zipinfo("run.json", zipfile.ZIP_DEFLATED), canon(entry))
            z.writestr(zipinfo("records.jsonl", zipfile.ZIP_DEFLATED), "".join(canon(r) + "\n" for r in records))
            if lines:
                z.writestr(zipinfo("files.jsonl", zipfile.ZIP_DEFLATED), "".join(canon(x) + "\n" for x in lines))
            if run.derivations:
                z.writestr(zipinfo("derivations.jsonl", zipfile.ZIP_DEFLATED),
                           "".join(canon(d) + "\n" for d in run.derivations))
            if run.rejected:
                z.writestr(zipinfo("rejected.jsonl", zipfile.ZIP_DEFLATED), "".join(canon(x) + "\n" for x in run.rejected))
            z.writestr(zipinfo("log.jsonl", zipfile.ZIP_DEFLATED),
                       canon({"ts_utc": f"2026-12-20T17:0{i}:15Z", "level": "info", "msg": "synthetic run", "progress": 1}) + "\n")
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if info.filename.startswith("files/"):
                    stored_files.append((info.filename[6:], info.file_size, seg, info.header_offset,
                                         info.compress_size, info.compress_type))
        if run.zip_patch:
            run.zip_patch(path)
        data = path.read_bytes()
        entry["containers"] = [{"name": seg, "size": len(data), "sha256": sha256(data)}]
        entry["entry_hash"] = run.entry_hash_override or sha256_hex(entry)
        prev = entry["entry_hash"] if not run.entry_hash_override else sha256_hex(
            {k: v for k, v in entry.items() if k != "entry_hash"})
        if run.after_seal:
            run.after_seal(path)
        entries.append(entry)
        all_records += [(run, r) for r in records]
        all_lines += [(run, x) for x in lines]
        all_derivations += [(run, n, d) for n, d in enumerate(run.derivations, 1)]

    if vec.drop_run is not None:
        dropped = entries.pop(vec.drop_run)
        (pkg / dropped["containers"][0]["name"]).unlink()
        gone = dropped["run_id"]
        all_records = [(r, x) for r, x in all_records if r.run_id != gone]
        all_lines = [(r, x) for r, x in all_lines if r.run_id != gone]
        all_derivations = [(r, n, d) for r, n, d in all_derivations if r.run_id != gone]
        stored_files = [f for f in stored_files if f[2] != dropped["containers"][0]["name"]]

    manifest = {"format": "arca", "format_version": "0.1", "package_id": PACKAGE_ID, "title": f"Test vector {vec.name}",
                "created_utc": "2026-12-20T17:00:00Z", "origin": None, "runs": entries, "signatures": []}
    if vec.index:
        write_index(pkg / "index.sqlite", entries, all_records, all_lines,
                    [] if vec.index_skip_files else stored_files, vec.index_patch)
    if vec.journal:
        write_journals(pkg / "journal", [r for _, r in all_records], vec.journal_tamper)
    if vec.manifest_patch:
        vec.manifest_patch(manifest)
    (pkg / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                                       newline="\n")
    full_valid, full_codes = vec.full if vec.full else vec.quick
    expected = {"vector": vec.name, "description": vec.description,
                "quick": {"valid": vec.quick[0], "error_codes": sorted(vec.quick[1]), "warning_codes": sorted(vec.warnings)},
                "full": {"valid": full_valid, "error_codes": sorted(full_codes), "warning_codes": sorted(vec.warnings)}}
    (out_dir / f"{vec.name}.expected.json").write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8",
                                                      newline="\n")


def write_index(path: Path, entries, records, lines, stored_files, patch=None) -> None:
    """Populate the optional position index per schemas/0.1/index.sql (reference for how a host fills it)."""
    con = sqlite3.connect(path)
    con.execute("PRAGMA page_size = 1024")  # keeps the small vectors small; one page per table and index
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(DDL.read_text(encoding="utf-8"))
    for e in entries:
        con.execute("INSERT INTO run VALUES (?,?)", (e["run_id"], e["entry_hash"]))
    mime = {x["sha256"]: x.get("mime") for _, x in lines}
    for sha, size, seg, offset, stored_length, method in stored_files:
        con.execute("INSERT INTO file(sha256, size, mime, segment, header_offset, stored_length, method) "
                    "VALUES (?,?,?,?,?,?,?)", (sha, size, mime.get(sha), seg, offset, stored_length, method))
    line_no: dict[str, int] = {}
    for run, r in records:
        device = r.get("device_id") or (run.devices[0]["device_id"] if len(run.devices) == 1 else None)  # every vector run writes one segment with one records.jsonl, in record order
        seg = f"containers/r-{run.run_id}-000.zip"
        line_no[seg] = line_no.get(seg, 0) + 1
        first = next((t["utc"] for t in r["times"] if t.get("utc")), None)
        con.execute("INSERT INTO record VALUES (?,?,?,?,?,?,?,?)",
                    (r["record_id"], r["type"], run.run_id, device, first, seg, "records.jsonl", line_no[seg]))
    if patch:
        patch(con)
    con.commit()
    con.close()


def export_receipt(record: str) -> dict:
    """A synthetic export receipt (spec 7) for one exported record; hashes are fixed placeholders."""
    return {"format": "arca-export-receipt", "format_version": "0.1", "receipt_id": "0193f4d0-0000-7000-8000-000000000001",
            "package_id": PACKAGE_ID, "package_title": "Synthetic package", "package_entry_hash": "e" * 64,
            "exported_utc": "2026-12-20T19:00:00Z", "operator": "analyst02",
            "exporter": {"name": "example-exporter", "version": "0.1.0"},
            "target": {"format": "lava", "format_version": "2", "description": "handed over on synthetic media"},
            "selection": {"records": 1, "files": 0, "criteria": {"record": record},
                          "record_list": {"name": "arca-export-records.txt", "sha256": sha256((record + "\n").encode())}},
            "sources": [{"run_id": RUN_IDS[0], "device_id": DEVICE["device_id"], "evidence_ref": DEVICE["evidence_ref"],
                         "parent_device_id": None, "records": 1, "files": 0,
                         "inputs": [{"name": "export.db", "sha256": sha256(INPUT_A)}]}],
            "outputs": [{"path": "_lava_artifacts.db", "size": 4096, "sha256": "f" * 64}],
            "x-example.case_number": "SYNTHETIC-CASE-1"}


def write_journals(folder: Path, records: list[dict], tamper: bool) -> None:
    folder.mkdir()
    target = records[0]["record_id"]
    writers = {
        "ws-analyst01-3f2a": [("analyst01", "tag.add", {"tag": "relevant"}, "all"),
                              ("analyst01", "comment.add", {"text": "Synthetic working note"}, "restricted")],
        "ws-analyst02-9c1b": [("analyst02", "review.set", {"state": "reviewed"}, "all"),
                              ("analyst02", "release.set", {"note": "synthetic release"}, "all"),
                              ("analyst02", "export.done", export_receipt(target), "all")],
    }
    for w, (writer, events) in enumerate(writers.items()):
        prev, lines = None, []
        for seq, (author, kind, payload, visibility) in enumerate(events, 1):
            ev = {"event_id": f"0193f4c0-0000-7000-8000-0000000{w}{seq:04d}", "package_id": PACKAGE_ID,
                  "writer_id": writer, "seq": seq, "author": author, "ts_utc": f"2026-12-20T18:{w}{seq}:00Z",
                  "kind": kind, "target": ({"run": RUN_IDS[0]} if kind == "release.set" else
                                           {"export": payload["receipt_id"]} if kind == "export.done" else {"record": target}),
                  "payload": payload, "visibility": visibility, "prev_hash": prev}
            ev["hash"] = sha256_hex(ev)
            prev = ev["hash"]
            lines.append(ev)
        if tamper and w == 0:
            lines[0]["payload"]["tag"] = "not-relevant"   # changed after hashing
        (folder / f"{writer}.jsonl").write_text("".join(canon(e) + "\n" for e in lines), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------------------------- defects
def flip_byte_in_stored_file(path: Path) -> None:
    data = bytearray(path.read_bytes())
    with zipfile.ZipFile(path) as z:
        info = next(i for i in z.infolist() if i.filename.startswith("files/"))
    start = info.header_offset + 30 + len(info.filename) + len(info.extra)
    data[start + 8] ^= 0x01
    path.write_bytes(bytes(data))


def rename_local_header(path: Path) -> None:
    """Change the local header name of the first files/ entry; the central directory keeps the right name."""
    data = bytearray(path.read_bytes())
    with zipfile.ZipFile(path) as z:
        info = next(i for i in z.infolist() if i.filename.startswith("files/"))
    pos = info.header_offset + 30 + len("files/")
    data[pos:pos + 64] = b"0" * 64
    path.write_bytes(bytes(data))


# ---------------------------------------------------------------------------------------------- vectors
def run_a(**kw) -> Run:
    return Run(RUN_IDS[0], "export.db", INPUT_A, records=all_types_records(),
               files={sha256(IMG): (IMG, "IMG_0001.png", "image/png"), sha256(JPG): (JPG, "IMG_0002.jpg", "image/jpeg")},
               derivations=[{"target": {"record": record_id(sha256(INPUT_A), "table=photos;rowid=1", "media")},
                             "kind": "ocr", "model": "example-ocr", "version": "1.0", "params": {"lang": "en"},
                             "confidence": 0.9, "result": {"text": "Synthetic text in photo"}}],
               rejected=[{"file": "records.jsonl", "line_number": 13,
                          "line": '{"type":"message","locator":"table=sms;rowid=99"}',
                          "reason": "message: 'raw' is a required property"}], **kw)


def run_b(**kw) -> Run:
    # References IMG stored in run A: deduplicated, only its name is delivered again.
    return Run(RUN_IDS[1], "history.db", INPUT_B,
               records=[message(10, "Synthetic message in run B", files=[{"sha256": sha256(IMG), "role": "attachment"}])],
               names_only=[(sha256(IMG), len(IMG), "IMG_0001_copy.png", "image/png")], **kw)


def run_c(**kw) -> Run:
    return Run(RUN_IDS[2], "extra.db", INPUT_C, records=[message(20, "Synthetic message in run C")], **kw)


def run_multi(sim: dict = SIM, **kw) -> Run:
    # One input with two devices (phone and SIM as separate extractions); every record names its device.
    phone_msg = dict(message(30, "Synthetic message on the phone"), device_id=DEVICE["device_id"])
    sim_sms = dict(message(31, "Synthetic SMS stored on the SIM"), device_id=SIM["device_id"])
    return Run(RUN_IDS[0], "multi.db", INPUT_A, records=[phone_msg, sim_sms], devices=[DEVICE, sim], **kw)


def drop_device(records: list[dict]) -> None:
    del records[1]["device_id"]


def unknown_device(records: list[dict]) -> None:
    records[0]["device_id"] = "dev-99"


def single(**kw) -> Run:
    return Run(RUN_IDS[0], "export.db", INPUT_A, records=[message(1)], **kw)


def bad_direction(records: list[dict]) -> None:
    records[0]["attrs"]["direction"] = "sideways"


def drop_raw(records: list[dict]) -> None:
    del records[0]["raw"]


def wrong_record_id(records: list[dict]) -> None:
    records[0]["record_id"] = "0" * 32


def swap_lines(con: sqlite3.Connection) -> None:
    con.execute("UPDATE record SET line = CASE line WHEN 1 THEN 2 WHEN 2 THEN 1 ELSE line END")


def vectors() -> list[Vector]:
    ok = (True, set())
    return [
        Vector("valid-minimal", "One run with one message record; no files, no journal.",
               [single()], ok, journal=False),
        Vector("valid-full", "Two runs (hash chain), every core record type, stored files deduplicated across runs, "
               "files.jsonl, a derivation, a rejected line counted in the manifest, two journal writers.",
               [run_a(), run_b()], ok),
        Vector("broken-prev-hash", "Run 2's prev_hash does not point to run 1's entry_hash (consistently written in "
               "run.json and covered by entry_hash): broken hash chain.",
               [run_a(), run_b(prev_hash_override="0" * 64)], (False, {"manifest.hash_chain.prev_hash"})),
        Vector("broken-entry-hash", "entry_hash of the only run is not the hash of the entry.",
               [single(entry_hash_override="f" * 64)], (False, {"manifest.hash_chain.entry_hash"}), journal=False),
        Vector("broken-run-removed", "The middle of three runs was removed from the manifest and its container "
               "deleted; the chain shows the gap.",
               [run_a(), run_b(), run_c()], (False, {"manifest.hash_chain.prev_hash"}), drop_run=1),
        Vector("broken-container-hash", "One byte of a stored file changed after the run was committed: the "
               "container SHA-256 no longer matches; full mode also finds the file hash.",
               [run_a(after_seal=flip_byte_in_stored_file)],
               (False, {"container.sha256"}), full=(False, {"container.sha256", "file.read", "file.sha256"})),
        Vector("broken-local-header", "The local file header of a stored file is not named files/<sha256> "
               "(the central directory is); container hashes are consistent.",
               [run_a(zip_patch=rename_local_header)],
               (False, {"container.local_header", "index.local_header_name"}),
               full=(False, {"container.local_header", "index.local_header_name", "file.read"})),
        Vector("broken-message-schema", "A message record with attrs.direction = 'sideways'.",
               [single()], (False, {"record.schema"}), journal=False, record_patch=bad_direction),
        Vector("broken-record-missing-raw", "A record without the required field 'raw'.",
               [single()], (False, {"record.schema"}), journal=False, record_patch=drop_raw),
        Vector("broken-manifest-missing-title", "manifest.json without the required field 'title'.",
               [single()], (False, {"manifest.schema"}), journal=False,
               manifest_patch=lambda m: m.pop("title")),
        Vector("broken-record-id", "A record whose record_id is not derived from source_sha256, locator and type.",
               [single()], (False, {"record.record_id"}), journal=False, record_patch=wrong_record_id),
        Vector("broken-index-missing-file", "Stored files are not in the index table 'file'.",
               [run_a()], (False, {"index.file_missing"}), index_skip_files=True),
        Vector("broken-index-record-position", "The position index points two records to each other's line; "
               "quick mode does not read record positions, full mode does.",
               [run_a()], ok, full=(False, {"index.record_position"}), journal=False, index_patch=swap_lines),
        Vector("valid-multi-device", "One run with two devices (phone and SIM); every record names its device.",
               [run_multi()], ok, journal=False),
        Vector("broken-record-device", "A run with two devices: one record names a device that is not listed, "
               "another names none.",
               [run_multi()], (False, {"record.device"}), journal=False,
               record_patch=lambda recs: (drop_device(recs), unknown_device(recs))),
        Vector("broken-device-parent", "A SIM card whose parent_device_id names no device of the package.",
               [run_multi(sim=dict(SIM, parent_device_id="dev-99"))], (False, {"manifest.devices"}), journal=False),
        Vector("valid-partial-import", "A run that took only the messages of one app; the run entry says so.",
               [single(selection={"types": ["message"], "apps": ["exampleapp"], "artifacts": None,
                                  "app_names": ["exampleapp", "invalid.example.app"], "artifact_prefixes": None,
                                  "records_left_out": 11, "records_without_app": 2})], ok, journal=False,
               warnings={"run.partial"}),
        Vector("valid-incomplete-records", "Items with missing parts (message without time and body, attachments the "
               "source does not deliver, call without party or time, contact without name, place without time): "
               "valid, reported as warning.",
               [Run(RUN_IDS[0], "export.db", INPUT_A, records=incomplete_records())], ok, journal=False,
               warnings={"record.incomplete"}),
        Vector("valid-no-index", "Two runs without the optional position index index.sqlite.",
               [run_a(), run_b()], ok, index=False),
        Vector("broken-journal-hash", "A journal event was changed after its hash was computed.",
               [run_a()], (False, {"journal.hash_chain.hash"}), journal_tamper=True),
        Vector("broken-format-version", "format_version 1.0, a major version the validator does not know.",
               [single()], (False, {"manifest.format_version"}), journal=False,
               manifest_patch=lambda m: m.__setitem__("format_version", "1.0")),
    ]


# ---------------------------------------------------------------------------------------------- readme and check
def write_readme(out_dir: Path, vecs: list[Vector]) -> None:
    lines = ["# ARCA test vectors", "",
             "Generated by `tests/make_vectors.py`; do not edit by hand. All data is synthetic.", "",
             "Each vector is a package `<name>.arca/` and `<name>.expected.json` with the result the reference "
             "validator (`tools/arca_validate`) must give: valid or not, and the exact set of error and warning codes, "
             "in quick mode and in full mode (`--full`).", "",
             "| Vector | Quick | Full | Description |", "| --- | --- | --- | --- |"]
    for v in vecs:
        full = v.full or v.quick
        fmt = lambda r: "valid" if r[0] else "invalid: " + ", ".join(f"`{c}`" for c in sorted(r[1]))
        lines.append(f"| `{v.name}` | {fmt(v.quick)} | {fmt(full)} | {v.description} |")
    (out_dir / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def generate(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    vecs = vectors()
    names = {v.name for v in vecs}
    for p in out_dir.iterdir():  # remove vectors that no longer exist
        stem = p.name.removesuffix(".arca").removesuffix(".expected.json")
        if stem not in names and p.name != "README.md":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    for v in vecs:
        build(v, out_dir)
    write_readme(out_dir, vecs)


def fingerprint(folder: Path) -> dict:
    """Content of a vector folder, without the values that depend on the deflate output."""
    fp = {}
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder).as_posix()
        if p.is_dir():
            continue
        if p.suffix == ".zip":
            with zipfile.ZipFile(p) as z:
                fp[rel] = [(i.filename, i.compress_type, i.CRC, i.file_size) for i in z.infolist()]
        elif p.name == "index.sqlite":
            con = sqlite3.connect(p)
            fp[rel] = [line for line in con.iterdump() if not line.startswith('INSERT INTO "run"')]
            fp[rel + ":runs"] = sorted(r[0] for r in con.execute("SELECT run_id FROM run"))
            con.close()
        elif p.name == "manifest.json":
            m = json.loads(p.read_text(encoding="utf-8"))
            for e in m.get("runs", []):
                for c in e.get("containers", []):
                    c.pop("sha256", None), c.pop("size", None)
                e.pop("entry_hash", None), e.pop("prev_hash", None)
            fp[rel] = m
        else:
            fp[rel] = p.read_bytes()
    return fp


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Generate the ARCA test vectors.")
    ap.add_argument("--check", action="store_true", help="exit 1 if tests/vectors/ differs from a fresh build")
    ap.add_argument("--out", type=Path, default=OUT, help="output folder (default: tests/vectors)")
    args = ap.parse_args(argv)
    if not args.check:
        generate(args.out)
        print(f"wrote {len(vectors())} vectors to {args.out}")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        generate(Path(tmp))
        fresh, current = fingerprint(Path(tmp)), fingerprint(args.out)
    if fresh != current:
        diff = sorted(set(fresh) ^ set(current)) or sorted(k for k in fresh if fresh[k] != current.get(k))
        print("tests/vectors is out of date; run: python tests/make_vectors.py", file=sys.stderr)
        for k in diff[:20]:
            print("  differs:", k, file=sys.stderr)
        return 1
    print("tests/vectors is up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
