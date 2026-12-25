# SPDX-License-Identifier: Apache-2.0
"""JSON Schemas, the timestamp encoding registry and index.sql."""
import copy
import datetime as dt
import json
import sqlite3
import tomllib
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from arca_validate.schemas import SchemaSet
from arca_validate.validator import INDEX_TABLES

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas" / "0.1"
S = SchemaSet(SCHEMAS)
SHA = "a" * 64
RUN = "0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e"
PKG = "0193f4b2-6c1e-7a3d-9f20-5b8e2c1d4a77"


@pytest.mark.parametrize("name", sorted(S.docs))
def test_schema_is_valid_draft_2020_12(name):
    Draft202012Validator.check_schema(S.docs[name])


@pytest.mark.parametrize("name", sorted(S.docs))
def test_schema_has_version_and_id(name):
    doc = S.docs[name]
    assert isinstance(doc.get("version"), str)
    assert doc["$id"].endswith("/" + name)


def test_record_types_discovered():
    assert set(S.record_types) == {"message", "call", "contact", "location", "media", "web_visit", "app_usage",
                                   "log_entry", "event", "finding", "other"}


def test_record_type_list_matches_record_type_schemas():
    """common.schema.json#/$defs/record_type must name every record type schema, so a new type is not forgotten."""
    names = S.docs["common.schema.json"]["$defs"]["record_type"]["enum"]
    assert len(names) == len(set(names))
    assert set(names) == set(S.record_types)
    assert all(S.record_types[n] == f"{n}.schema.json" for n in names)


@pytest.mark.parametrize("selection", [
    {"types": ["message"], "apps": None, "artifacts": None, "records_left_out": None},
    {"apps": ["exampleapp"], "app_names": ["exampleapp", "invalid.example.app"], "records_left_out": 3},
    {"artifacts": ["Chats"], "artifact_prefixes": None, "records_left_out": 0},
], ids=["types only", "apps only", "artifacts only"])
def test_selection_with_one_restriction_is_valid(selection):
    assert S.errors("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"], selection)) == []


@pytest.mark.parametrize("extra, ok", [
    ({"tz_assumed": "unknown", "utc": None}, True),
    ({"tz_assumed": "unknown"}, True),
    ({"tz_assumed": "unknown", "utc": "2026-02-01T10:00:00Z"}, False),
    ({"tz_assumed": "Europe/Berlin", "utc": "2026-02-01T09:00:00Z"}, True),
    ({"tz_assumed": None, "utc": "2026-02-01T09:00:00Z"}, True),
    ({"utc": "2026-02-01T09:00:00Z"}, True),
], ids=["unknown, utc null", "unknown, utc absent", "unknown with utc", "zone with utc", "null with utc", "utc only"])
def test_time_in_unknown_zone_has_no_utc(extra, ok):
    """Spec 6.3: a local time whose zone is unknown must not carry a UTC value."""
    time = {"role": "captured", "raw": "2026-02-01T10:00:00", "encoding": "iso8601", **extra}
    record = {"type": "media", "locator": "file=1", "times": [time], "parties": [], "text": None,
              "files": [{"sha256": SHA, "role": "self"}], "attrs": {"media_kind": "image"}, "raw": {"id": 1}}
    assert (S.errors("media.schema.json", record) == []) is ok


@pytest.mark.parametrize("rtype", ["message", "call", "contact", "location", "media", "event", "app_usage"])
def test_app_id_and_display_name(rtype):
    """Spec 5.2: these types name their app by id and by display name, each independent of the other."""
    attrs = S.docs[f"{rtype}.schema.json"]["properties"]["attrs"]["properties"]
    assert attrs["app_name"]["type"] == ["string", "null"] and "app" in attrs


def test_plugin_output_types_match_record_types():
    enum = S.docs["plugin.schema.json"]["properties"]["output"]["properties"]["types"]["items"]["enum"]
    assert set(enum) == set(S.record_types)


# ------------------------------------------------------------------ examples from the specification
SPEC_RECORD = {"type": "message", "locator": "table=sms;rowid=4711",
               "times": [{"role": "sent", "raw": "694287600", "encoding": "apple_cocoa_seconds", "tz_assumed": "UTC"}],
               "parties": [{"role": "from", "kind": "phone", "value": "+999 0000001"}],
               "text": "Synthetic test message", "attrs": {"service": "sms", "direction": "incoming"},
               "files": [], "raw": {"rowid": 4711, "date": 694287600, "text": "Synthetic test message"}}

SPEC_RUN = {"run_id": RUN, "kind": "import", "plugin": {"name": "example-importer", "version": "0.1.0"},
            "tool": {"name": "ExampleTool", "version": "1"}, "host": {"name": "host", "version": "1"},
            "started_utc": "2026-12-20T17:01:00Z", "finished_utc": "2026-12-20T17:09:30Z", "operator": "analyst01",
            "inputs": [{"name": "export.db", "size": 104857600, "sha256": SHA, "md5": None, "sha1": None}],
            "containers": [{"name": "containers/r-0193f4b3-000.zip", "size": 3758096384, "sha256": SHA}],
            "counts": {"records": 1250000, "files": 84000, "rejected": 12}, "prev_hash": None, "entry_hash": SHA}

SPEC_MANIFEST = {"format": "arca", "format_version": "0.1", "package_id": PKG, "title": "Synthetic test case 01",
                 "created_utc": "2026-12-20T17:00:00Z", "origin": None, "runs": [SPEC_RUN], "signatures": []}

SPEC_EVENT = {"event_id": RUN, "package_id": PKG, "writer_id": "ws-analyst01-3f2a", "seq": 42, "author": "analyst01",
              "ts_utc": "2026-12-20T18:02:11Z", "kind": "tag.add", "target": {"record": "5d41402abc4b2a76b9719d911017c592"},
              "payload": {"tag": "relevant"}, "visibility": "all", "prev_hash": SHA, "hash": SHA}

SPEC_RECEIPT = {"format": "arca-export-receipt", "format_version": "0.1", "receipt_id": RUN, "package_id": PKG,
                "package_entry_hash": SHA, "exported_utc": "2026-12-21T10:00:00Z", "operator": "analyst01",
                "exporter": {"name": "arca-to-lava", "version": "0.1.0"}, "target": {"format": "lava", "format_version": "2"},
                "selection": {"records": 2, "files": 1, "criteria": {"types": ["message"]}, "record_list": None},
                "sources": [{"run_id": RUN, "device_id": "dev-01", "evidence_ref": "EXHIBIT-1", "records": 2, "files": 1,
                             "inputs": [{"name": "export.db", "sha256": SHA}]}],
                "outputs": [{"path": "_lava_artifacts.db", "size": 8192, "sha256": SHA}], "x-lab.case": "1/2026"}

SPEC_EXPORT_EVENT = dict(SPEC_EVENT, kind="export.done", target={"export": RUN}, payload=SPEC_RECEIPT)

SPEC_PLUGIN_TOML = """
[plugin]
name = "example-importer"
kind = "importer"
version = "0.1.0"
arca = "0.1"
license = "Apache-2.0"
entrypoint = { windows-x64 = "bin/example-importer.exe", linux-x64 = "bin/example-importer" }

[input]
accepts = ["sqlite"]
detect = { filename = ["export.db"] }

[output]
types = ["message", "call", "contact", "other"]

[resources]
gpu = "none"
memory_mb = 2048
timeout_s = 0
"""

SPEC_JOB = {"arca": "0.1", "job_id": RUN, "kind": "importer",
            "inputs": [{"path": "/work/in/export.db", "sha256": SHA, "size": 104857600}], "params": {},
            "device": {"device_id": "dev-01", "label": "Phone A"}, "output_dir": "/work/job-0193f4b3/out",
            "temp_dir": "/work/job-0193f4b3/tmp"}


@pytest.mark.parametrize("schema, instance", [
    ("message.schema.json", SPEC_RECORD),
    ("manifest.schema.json", SPEC_MANIFEST),
    ("journal-event.schema.json", SPEC_EVENT),
    ("plugin.schema.json", tomllib.loads(SPEC_PLUGIN_TOML)),
    ("job.schema.json", SPEC_JOB),
    ("run.schema.json", {k: v for k, v in SPEC_RUN.items() if k not in ("containers", "entry_hash")}),
    ("export-receipt.schema.json", SPEC_RECEIPT),
    ("journal-event.schema.json", SPEC_EXPORT_EVENT),
], ids=["record 8.4", "manifest 3", "journal 7", "plugin 8.2", "job 8.3", "run.json", "receipt 7", "export event 7"])
def test_spec_examples_are_valid(schema, instance):
    assert S.errors(schema, instance) == []


def changed(base, path, value=None, delete=False):
    obj = copy.deepcopy(base)
    node = obj
    for key in path[:-1]:
        node = node[key]
    if delete:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return obj


@pytest.mark.parametrize("schema, instance", [
    ("message.schema.json", changed(SPEC_RECORD, ["attrs", "direction"], "sideways")),
    ("message.schema.json", changed(SPEC_RECORD, ["missing_files"], [{"role": "attachment"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["missing_files"], [{"role": "attachment", "reason": "lost"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["missing_files"], [{"role": "voicemail", "reason": "unknown"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["missing_files"], [{"role": "x-acme.blob", "reason": "unknown"}])),
    ("message.schema.json", changed(SPEC_RECORD, ["raw"], delete=True)),
    ("message.schema.json", changed(SPEC_RECORD, ["attrs", "unknown"], 1)),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["title"], delete=True)),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["format_version"], "1.0")),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "entry_hash"], delete=True)),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"], {"types": ["message"]})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"types": ["mesage"], "records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"types": None, "apps": None, "artifacts": None, "records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"], {"records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"apps": ["exampleapp"], "app_names": [], "records_left_out": 0})),
    ("manifest.schema.json", changed(SPEC_MANIFEST, ["runs", 0, "selection"],
                                     {"apps": ["exampleapp"], "artifact_prefixes": [], "records_left_out": 0})),
    ("journal-event.schema.json", changed(SPEC_EVENT, ["payload"], {})),
    ("journal-event.schema.json", changed(SPEC_EVENT, ["target"], {"run": RUN})),
    ("job.schema.json", changed(SPEC_JOB, ["output_dir"], delete=True)),
    ("export-receipt.schema.json", changed(SPEC_RECEIPT, ["outputs", 0, "sha256"], delete=True)),
    ("export-receipt.schema.json", changed(SPEC_RECEIPT, ["case_number"], "1/2026")),
    ("journal-event.schema.json", changed(SPEC_EXPORT_EVENT, ["target"], {"record": "5d41402abc4b2a76b9719d911017c592"})),
    ("journal-event.schema.json", changed(SPEC_EXPORT_EVENT, ["payload"], {"tag": "x"})),
    ("journal-event.schema.json", changed(SPEC_EVENT, ["target"], {"export": RUN})),
], ids=["bad direction", "missing file without reason", "missing file with bad reason",
        "missing file with role of another type", "missing file with x- role where files[] has none", "no raw", "unnamespaced attr", "no title", "major 1",
        "no entry_hash", "selection without count", "selection type typo", "selection all null",
        "selection restricts nothing", "selection empty app_names", "selection empty artifact_prefixes","tag without tag", "tag on run", "job without output_dir",
        "receipt output without hash", "receipt field without x- prefix", "export on record", "export without receipt",
        "tag on export"])
def test_invalid_examples_are_rejected(schema, instance):
    assert S.errors(schema, instance) != []


@pytest.mark.parametrize("role, ok", [("voicemail", True), ("x-acme.blob", True), ("attachment", False)])
def test_missing_file_role_follows_files_role_of_type(role, ok):
    call = {"type": "call", "locator": "table=calls;rowid=1", "times": [], "parties": [], "files": [],
            "missing_files": [{"role": role, "reason": "not_in_source"}], "attrs": {}, "raw": {}}
    assert (S.errors("call.schema.json", call) == []) == ok


# ------------------------------------------------------------------ timestamp encodings
REGISTRY = json.loads((SCHEMAS / "timestamp-encodings.json").read_text(encoding="utf-8"))
UNIT_SECONDS = {"s": 1, "ms": 1e-3, "us": 1e-6, "ns": 1e-9, "100ns": 1e-7}


def test_registry_matches_its_schema():
    assert S.errors("timestamp-encodings.schema.json", REGISTRY) == []


def test_registry_names_match_schema_enum():
    enum = S.docs["timestamp-encodings.schema.json"]["$defs"]["registered_name"]["enum"]
    assert [e["name"] for e in REGISTRY["encodings"]] == enum


@pytest.mark.parametrize("enc", REGISTRY["encodings"], ids=[e["name"] for e in REGISTRY["encodings"]])
def test_registry_examples_convert_to_their_utc(enc):
    raw, utc = enc["example"]["raw"], enc["example"]["utc"]
    expected = dt.datetime.fromisoformat(utc.replace("Z", "+00:00"))
    if enc["epoch"]:
        epoch = dt.datetime.fromisoformat(enc["epoch"].replace("Z", "+00:00"))
        # integer arithmetic avoids float rounding for nanosecond values
        per_second = round(1 / UNIT_SECONDS[enc["unit"]])
        got = epoch + dt.timedelta(seconds=raw // per_second, microseconds=(raw % per_second) * 1_000_000 // per_second)
    elif enc["name"] == "iso8601":
        got = dt.datetime.fromisoformat(raw).astimezone(dt.timezone.utc)
    else:  # text, pattern as in the mapping file example, tz_assumed UTC
        got = dt.datetime.strptime(raw, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
    assert got == expected


# ------------------------------------------------------------------ index.sql
def test_index_sql_creates_required_tables_and_indexes():
    con = sqlite3.connect(":memory:")
    con.executescript((SCHEMAS / "index.sql").read_text(encoding="utf-8"))
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(INDEX_TABLES) <= tables
    index_cols = set()
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"):
        table = con.execute("SELECT tbl_name FROM sqlite_master WHERE name=?", (name,)).fetchone()[0]
        cols = tuple(r[2] for r in con.execute(f"PRAGMA index_info('{name}')"))
        index_cols.add((table, cols))
    required = {("record", ("type", "ts_utc")), ("record", ("run_id",))}
    assert required <= index_cols
