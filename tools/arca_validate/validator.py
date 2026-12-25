# SPDX-License-Identifier: Apache-2.0
"""Reference validator for ARCA packages.

Checks: package layout and names, manifest schema, run hash chain (RFC 8785), container size and SHA-256,
every container entry against its schema, record ids, references between records and files. Full mode additionally
checks the SHA-256 of every stored file. JSONL entries are streamed, not read into memory.
"""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
import zlib
from collections import Counter, defaultdict
from pathlib import Path

from .jcs import CanonicalizationError, sha256_hex
from .report import Report
from .schemas import DEFAULT_ROOT, SchemaSet, find_folder
from .zipcheck import ZipHeaderError, read_local_header

TOP_LEVEL = {"manifest.json", "containers", "ext"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
RECORDS_RE = re.compile(r"^records(-[0-9]{3})?\.jsonl$")
SEGMENT_RE = re.compile(r"^r-[0-9a-f-]+-[0-9]{3}\.zip$")
RESERVED_NAMES = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
FORBIDDEN_CHARS = set('<>:"\\|?*')
CHUNK = 1 << 20


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def record_id(source_sha256: str, locator: str, rtype: str) -> str:
    return hashlib.sha256(f"{source_sha256}\x00{locator}\x00{rtype}".encode("utf-8")).hexdigest()[:32]


def missing_parts(rec: dict) -> list[str]:
    """What a complete record of its type has and this one lacks (spec 5.2). Not an error: sources are incomplete."""
    attrs = rec.get("attrs") if isinstance(rec.get("attrs"), dict) else {}
    rtype, times, parties = rec.get("type"), rec.get("times"), rec.get("parties")
    out = []
    if rtype == "message":
        thread = attrs.get("thread")
        if not times and not (isinstance(thread, dict) and thread.get("id")):
            out.append("neither time nor thread id")
        if not (rec.get("text") or rec.get("files") or rec.get("missing_files")
                or attrs.get("kind") in ("system", "call_event", "location", "contact")):
            out.append("no text, file, missing file or kind that explains the empty body")
    elif rtype == "call":
        if not times:
            out.append("no time")
        if not parties:
            out.append("no party")
    elif rtype == "contact":
        if not attrs.get("name") and not any(isinstance(p, dict) and p.get("role") == "contact" for p in parties or []):
            out.append("neither name nor identifier")
    elif rtype == "location":
        if not times:
            out.append("no time")
    return out


def name_problem(name: str) -> str | None:
    """Why a path component is not valid on NTFS, ext4 and exFAT, or None."""
    if not name.isascii():
        return "not ASCII"
    if any(ord(c) < 0x20 for c in name) or FORBIDDEN_CHARS & set(name):
        return "contains a character not allowed on NTFS/exFAT"
    if name.endswith((" ", ".")):
        return "ends with a space or dot"
    if name.split(".")[0].lower() in RESERVED_NAMES:
        return "reserved device name on Windows"
    return None


class _Run:
    """What the validator collects about one run while reading its containers."""

    def __init__(self, index: int, entry: dict):
        self.index = index
        self.entry = entry
        self.run_id = entry.get("run_id")
        plugin = entry.get("plugin") if isinstance(entry.get("plugin"), dict) else {}
        self.plugin = plugin.get("name")
        self.plugin_version = plugin.get("version")
        self.input_hashes = {i.get("sha256") for i in entry.get("inputs", []) if isinstance(i, dict)}
        devices = entry.get("devices") if isinstance(entry.get("devices"), list) else []
        self.device_list = [d.get("device_id") for d in devices if isinstance(d, dict)]
        self.devices = set(self.device_list)
        self.records = 0
        self.rejected = 0
        self.incomplete: Counter = Counter()      # (record type, what is missing) -> records


class Validator:
    def __init__(self, package: Path, full: bool = False, schema_root: Path = DEFAULT_ROOT):
        self.pkg = package
        self.full = full
        self.schema_root = schema_root
        self.r = Report(str(package), "full" if full else "quick")
        self.schemas: SchemaSet | None = None
        self.manifest: dict = {}
        self.runs: list[_Run] = []
        self.segment_names: set[str] = set()
        self.stored: dict[str, list[tuple[str, zipfile.ZipInfo]]] = defaultdict(list)  # sha256 -> (segment, info)
        self.record_ids: set[bytes] = set()       # 16-byte record ids, kept compact for large packages
        self.referenced: dict[str, str] = {}      # sha256 -> first place that references it

    # ------------------------------------------------------------------ entry point
    def run(self) -> Report:
        if not self.pkg.is_dir():
            self.r.error("layout.not_a_directory", str(self.pkg), "package is not a directory")
            return self.r
        self.check_layout()
        if not self.load_manifest():
            return self.r
        self.check_manifest()
        self.check_containers()
        self.report_incomplete()
        self.check_references()
        self.r.stats = {"runs": len(self.runs), "containers": len(self.segment_names),
                        "records": sum(run.records for run in self.runs), "files": len(self.stored)}
        return self.r

    # ------------------------------------------------------------------ layout
    def check_layout(self) -> None:
        r = self.r
        for required, kind in (("manifest.json", "file"), ("containers", "dir")):
            p = self.pkg / required
            if not (p.is_file() if kind == "file" else p.is_dir()):
                r.error("layout.missing", required, f"required {kind} is missing")
        for p in sorted(self.pkg.iterdir()):
            if p.name not in TOP_LEVEL:
                r.warning("layout.unexpected", p.name, "not part of the ARCA package layout")
        folder = self.pkg / "containers"
        if folder.is_dir():
            for p in sorted(folder.iterdir()):
                if p.name.endswith(".partial"):
                    r.warning("container.partial", f"containers/{p.name}",
                              "left over from an unfinished write; not part of the package")
        seen: dict[str, str] = {}
        for p in sorted(self.pkg.rglob("*")):
            rel = p.relative_to(self.pkg).as_posix()
            if rel.startswith("ext/"):
                continue
            problem = name_problem(p.name)
            if problem:
                r.error("layout.name", rel, problem)
            low = rel.lower()
            if low in seen and seen[low] != rel:
                r.error("layout.name", rel, f"differs from {seen[low]} only by case")
            seen[low] = rel

    # ------------------------------------------------------------------ manifest
    def load_manifest(self) -> bool:
        path = self.pkg / "manifest.json"
        if not path.is_file():
            return False
        try:
            self.manifest = json.loads(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            self.r.error("manifest.json", "manifest.json", f"not valid UTF-8 JSON: {e}")
            return False
        if not isinstance(self.manifest, dict):
            self.r.error("manifest.json", "manifest.json", "top level is not an object")
            return False
        if self.manifest.get("format") != "arca":
            self.r.error("manifest.format", "manifest.json", "format is not 'arca'")
        version = self.manifest.get("format_version")
        folder = find_folder(self.schema_root, version) if isinstance(version, str) else None
        if folder is None:
            self.r.error("manifest.format_version", "manifest.json",
                         f"unsupported format_version {version!r}; no schemas for it in {self.schema_root}")
            return False
        self.schemas = SchemaSet(folder)
        runs = self.manifest.get("runs")
        self.runs = [_Run(i, e) for i, e in enumerate(runs) if isinstance(e, dict)] if isinstance(runs, list) else []
        return True

    def check_manifest(self) -> None:
        r = self.r
        for msg in self.schemas.errors("manifest.schema.json", self.manifest):
            r.error("manifest.schema", "manifest.json", msg)
        prev = None
        seen_ids: set = set()
        all_devices = {d for run in self.runs for d in run.devices}
        for run in self.runs:
            where = f"manifest.json runs[{run.index}]"
            if len(run.device_list) != len(run.devices):
                self.r.error("manifest.devices", where, "a device_id is listed more than once in devices")
            for d in run.entry.get("devices") or ():
                parent = d.get("parent_device_id") if isinstance(d, dict) else None
                if parent is not None and (parent == d.get("device_id") or parent not in all_devices):
                    r.error("manifest.devices", where,
                            f"parent_device_id {parent!r} of {d.get('device_id')!r} is not another device of the package")
            if run.run_id in seen_ids:
                r.error("manifest.run_id", where, f"run_id {run.run_id} appears twice")
            seen_ids.add(run.run_id)
            sel = run.entry.get("selection")
            if isinstance(sel, dict):
                what = "; ".join(f"{k}: {', '.join(map(str, sel[k]))}" for k in ("types", "apps", "artifacts") if sel.get(k))
                left_out = sel.get("records_left_out")
                r.warning("run.partial", where, f"only a part of the input was taken ({what or 'see selection'}); "
                          f"records left out: {'not counted' if left_out is None else left_out}")
            if run.entry.get("prev_hash") != prev:
                r.error("manifest.hash_chain.prev_hash", where,
                        f"prev_hash is {run.entry.get('prev_hash')!r}, expected {prev!r}")
            body = {k: v for k, v in run.entry.items() if k != "entry_hash"}
            try:
                expected = sha256_hex(body)
            except CanonicalizationError as e:
                r.error("manifest.hash_chain.entry_hash", where, f"cannot canonicalize: {e}")
                expected = None
            if expected and run.entry.get("entry_hash") != expected:
                r.error("manifest.hash_chain.entry_hash", where,
                        f"entry_hash is {run.entry.get('entry_hash')!r}, computed {expected}")
            prev = run.entry.get("entry_hash")

    # ------------------------------------------------------------------ containers
    def check_containers(self) -> None:
        r = self.r
        listed: set[str] = set()
        for run in self.runs:
            for ci, c in enumerate(run.entry.get("containers") or []):
                if not isinstance(c, dict) or not isinstance(c.get("name"), str):
                    continue
                name = c["name"]
                where = f"manifest.json runs[{run.index}].containers[{ci}]"
                if name in listed:
                    r.error("container.duplicate", where, f"{name} is listed twice")
                    continue
                listed.add(name)
                path = self.pkg / name
                if not (name.startswith("containers/") and SEGMENT_RE.match(name[len("containers/"):])):
                    r.error("container.name", where, f"{name} does not match containers/r-<run_id>-NNN.zip")
                if not path.is_file():
                    r.error("container.missing", name, "listed in the manifest but not present")
                    continue
                self.segment_names.add(name)
                size = path.stat().st_size
                if size != c.get("size"):
                    r.error("container.size", name, f"size is {size}, manifest says {c.get('size')}")
                digest = sha256_file(path)
                if digest != c.get("sha256"):
                    r.error("container.sha256", name, f"SHA-256 is {digest}, manifest says {c.get('sha256')}")
                # Entries are checked even if the hash is wrong: it shows what else is wrong and avoids follow-up errors.
                self.check_segment(run, name, path)
        folder = self.pkg / "containers"
        if folder.is_dir():
            for p in sorted(folder.glob("*.zip")):
                if f"containers/{p.name}" not in listed:
                    r.error("container.unlisted", f"containers/{p.name}", "not listed in the manifest; cannot be verified")
        for run in self.runs:
            counts = run.entry.get("counts") if isinstance(run.entry.get("counts"), dict) else {}
            where = f"manifest.json runs[{run.index}].counts"
            if counts.get("records") is not None and counts.get("records") != run.records:
                r.error("counts.records", where, f"records is {counts.get('records')}, containers hold {run.records}")
            if counts.get("rejected") is not None and counts.get("rejected") != run.rejected:
                r.error("counts.rejected", where, f"rejected is {counts.get('rejected')}, containers hold {run.rejected}")

    def check_segment(self, run: _Run, name: str, path: Path) -> None:
        r = self.r
        try:
            z = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as e:
            r.error("container.zip", name, f"not a readable ZIP file: {e}")
            return
        with z, open(path, "rb") as raw:
            names = [i.filename for i in z.infolist()]
            for dup, n in Counter(names).items():
                if n > 1:
                    r.error("container.entry_duplicate", f"{name}:{dup}", f"entry appears {n} times")
            if "run.json" not in names:
                r.error("container.run_json", name, "run.json is missing")
            for info in z.infolist():
                entry = info.filename
                where = f"{name}:{entry}"
                if entry.startswith("files/"):
                    sha = entry[len("files/"):]
                    if not SHA256_RE.match(sha):
                        r.error("container.entry_name", where, "file entries must be named files/<sha256>")
                        continue
                    self.check_local_header(raw, info, where)
                    self.stored[sha].append((name, info))
                    if self.full:
                        self.check_file_hash_zip(z, info, sha, where)
                elif entry == "run.json":
                    self.check_run_json(run, z, info, where)
                elif RECORDS_RE.match(entry):
                    self.read_jsonl(z, info, where, lambda obj, w: self.check_record(run, obj, w))
                elif entry == "files.jsonl":
                    self.read_jsonl(z, info, where, lambda obj, w: self.check_files_line(run, obj, w))
                elif entry == "log.jsonl":
                    self.read_jsonl(z, info, where, lambda obj, w: self.check_simple("log-line.schema.json", "log", obj, w))
                elif entry == "rejected.jsonl":
                    self.read_jsonl(z, info, where, lambda obj, w: self.check_rejected(run, obj, w))
                elif entry.endswith("/"):
                    continue
                else:
                    r.warning("container.unknown_entry", where, "not an ARCA container entry")

    def check_local_header(self, raw, info: zipfile.ZipInfo, where: str) -> None:
        try:
            header = read_local_header(raw, info.header_offset)
        except ZipHeaderError as e:
            self.r.error("container.local_header", where, str(e))
            return
        if header.name != info.filename:
            self.r.error("container.local_header", where,
                         f"local header name {header.name!r} differs from the central directory")

    def check_file_hash_zip(self, z: zipfile.ZipFile, info: zipfile.ZipInfo, sha: str, where: str) -> None:
        h = hashlib.sha256()
        try:
            with z.open(info) as f:
                for block in iter(lambda: f.read(CHUNK), b""):
                    h.update(block)
        except (zipfile.BadZipFile, OSError, zlib.error) as e:
            self.r.error("file.read", where, f"cannot read: {e}")
            return
        if h.hexdigest() != sha:
            self.r.error("file.sha256", where, f"content SHA-256 is {h.hexdigest()}")

    def read_jsonl(self, z: zipfile.ZipFile, info: zipfile.ZipInfo, where: str, handle) -> None:
        try:
            with z.open(info) as f:
                for no, raw_line in enumerate(f, 1):
                    try:
                        line = raw_line.decode("utf-8")
                    except UnicodeDecodeError as e:
                        self.r.error("jsonl.utf8", f"{where} line {no}", f"not UTF-8: {e}")
                        continue
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError as e:
                        self.r.error("jsonl.json", f"{where} line {no}", f"not valid JSON: {e}")
                        continue
                    if not isinstance(obj, dict):
                        self.r.error("jsonl.json", f"{where} line {no}", "line is not a JSON object")
                        continue
                    handle(obj, f"{where} line {no}")
        except (zipfile.BadZipFile, OSError, zlib.error, EOFError) as e:
            self.r.error("container.entry_read", where, f"cannot read: {e}")

    def check_run_json(self, run: _Run, z: zipfile.ZipFile, info: zipfile.ZipInfo, where: str) -> None:
        try:
            obj = json.loads(z.read(info).decode("utf-8"))
        except (ValueError, zipfile.BadZipFile) as e:
            self.r.error("run_json.json", where, f"not valid JSON: {e}")
            return
        for msg in self.schemas.errors("run.schema.json", obj):
            self.r.error("run_json.schema", where, msg)
        if not isinstance(obj, dict):
            return
        expected = {k: v for k, v in run.entry.items() if k not in ("containers", "entry_hash")}
        if "prev_hash" not in obj:
            expected.pop("prev_hash", None)
        for key in sorted(set(expected) | set(obj)):
            if expected.get(key) != obj.get(key):
                self.r.error("run_json.mismatch", where, f"{key} differs from the manifest run entry")

    def check_record(self, run: _Run, rec: dict, where: str) -> None:
        r = self.r
        run.records += 1
        rtype = rec.get("type")
        schema = self.schemas.record_types.get(rtype)
        if schema is None:
            r.error("record.unknown_type", where, f"unknown record type {rtype!r}")
        else:
            for msg in self.schemas.errors(schema, rec):
                r.error("record.schema", where, f"{rtype}: {msg}")
            for part in missing_parts(rec):
                run.incomplete[rtype, part] += 1
        for msg in self.schemas.host_field_errors(rec):
            r.error("record.host_fields", where, msg)
        rid = rec.get("record_id")
        prov = rec.get("provenance") if isinstance(rec.get("provenance"), dict) else {}
        if isinstance(rid, str):
            key = bytes.fromhex(rid) if len(rid) == 32 and all(c in "0123456789abcdef" for c in rid) else rid.encode()
            if key in self.record_ids:
                r.error("record.duplicate_id", where, f"record_id {rid} occurs more than once")
            self.record_ids.add(key)
            src, loc = prov.get("source_sha256"), rec.get("locator")
            if isinstance(src, str) and isinstance(loc, str) and isinstance(rtype, str):
                expected = record_id(src, loc, rtype)
                if rid != expected:
                    r.error("record.record_id", where, f"record_id is {rid}, computed {expected}")
        self.check_device(run, rec, where, "record.device")
        if rec.get("run_id") != run.run_id:
            r.error("record.run_id", where, f"run_id is {rec.get('run_id')!r}, the run is {run.run_id}")
        if prov:
            if prov.get("run_id") != run.run_id:
                r.error("record.provenance", where, "provenance.run_id differs from the run")
            if prov.get("locator") != rec.get("locator"):
                r.error("record.provenance", where, "provenance.locator differs from the record locator")
            if (prov.get("plugin"), prov.get("plugin_version")) != (run.plugin, run.plugin_version):
                r.error("record.provenance", where, "provenance plugin/plugin_version differ from the run")
            src = prov.get("source_sha256")
            if src not in run.input_hashes:
                self.referenced.setdefault(src, where + " provenance.source_sha256")
        for i, f in enumerate(rec.get("files") or []):
            if isinstance(f, dict) and isinstance(f.get("sha256"), str):
                self.referenced.setdefault(f["sha256"], f"{where} files[{i}]")

    def report_incomplete(self) -> None:
        """One warning per run, record type and missing part, not one per record."""
        for run in self.runs:
            for (rtype, part), n in sorted(run.incomplete.items()):
                self.r.warning("record.incomplete", f"run {run.run_id}", f"{n} {rtype} record(s): {part}")

    def check_files_line(self, run: _Run, obj: dict, where: str) -> None:
        for msg in self.schemas.errors("files-line.schema.json", obj):
            self.r.error("files_line.schema", where, msg)
        self.check_device(run, obj, where, "files_line.device")
        if isinstance(obj.get("sha256"), str):
            self.referenced.setdefault(obj["sha256"], where)

    def check_device(self, run: _Run, obj: dict, where: str, code: str) -> None:
        """Spec 3: device_id is one of the run's devices; required if the run has several."""
        dev = obj.get("device_id")
        if dev is not None and dev not in run.devices:
            self.r.error(code, where, f"device_id {dev!r} is not one of the run's devices")
        elif dev is None and len(run.devices) > 1:
            self.r.error(code, where, "device_id is missing; the run has several devices")

    def check_rejected(self, run: _Run, obj: dict, where: str) -> None:
        run.rejected += 1
        self.check_simple("rejected-line.schema.json", "rejected", obj, where)

    def check_simple(self, schema: str, code: str, obj: dict, where: str) -> None:
        for msg in self.schemas.errors(schema, obj):
            self.r.error(f"{code}.schema", where, msg)

    # ------------------------------------------------------------------ references
    def check_references(self) -> None:
        for sha, where in self.referenced.items():
            if sha not in self.stored:
                self.r.error("reference.file_missing", where, f"file {sha} is not stored in any container")
        for sha, places in self.stored.items():
            if len(places) > 1:
                self.r.warning("file.stored_twice", f"files/{sha}",
                               "stored in " + ", ".join(seg for seg, _ in places) + "; should be deduplicated")


def validate(package, full: bool = False, schema_root: Path | None = None) -> Report:
    """Validate an ARCA package directory and return the report."""
    return Validator(Path(package), full=full, schema_root=Path(schema_root) if schema_root else DEFAULT_ROOT).run()
