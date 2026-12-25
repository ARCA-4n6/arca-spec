# arca-validate

Reference validator for ARCA packages. It checks a package directory against the specification (`spec/arca-0.1.md`) and the JSON Schemas of the package's `format_version` (`schemas/<format_version>/`).

## Usage

```
python -m arca_validate <package> [--full] [--json] [--schemas DIR]     # with tools/ on PYTHONPATH
arca-validate <package> [--full] [--json] [--schemas DIR]               # after pip install
```

| Option | Meaning |
| --- | --- |
| `--full` | Also read every stored file and check its SHA-256 (spec section 4, rule 7). Without it, file content is not read. |
| `--json` | Print the report as JSON instead of text. |
| `--schemas DIR` | Folder with one subfolder per format version. Default: `schemas/` of this repository. Required when the package is installed without the repository. |

Exit code **0** = valid, **1** = invalid. Warnings do not make a package invalid.

Offline install: `pip install --no-build-isolation --no-index --find-links <wheel folder> .` (dependencies in `requirements.txt`, licenses in `DEPENDENCIES.md`).

## What is checked

| Area | Checks |
| --- | --- |
| Layout | `manifest.json` and `containers/` present; unknown top-level entries; names ASCII, valid on NTFS/ext4/exFAT, unique ignoring case; left-over `.partial` segments |
| Manifest | Schema of the `format_version`; unique `run_id`s; hash chain: `prev_hash` links to the previous run, `entry_hash` = SHA-256 over the RFC 8785 canonical JSON of the entry without `entry_hash` |
| Containers | Listed segments exist; size and SHA-256 as in the manifest; no unlisted segments; readable ZIP; `run.json` present and equal to the manifest entry (without `containers`, `entry_hash`); entry names; local header name equals the central directory name for every `files/<sha256>` entry |
| Container entries | Every line of `records*.jsonl` against the schema of its record type plus the host fields (`record_id`, `run_id`, `provenance`); `files.jsonl`, `log.jsonl`, `rejected.jsonl` against their schemas |
| Records | `record_id` = first 32 hex of SHA-256 over `source_sha256 \x00 locator \x00 type`; unique in the package; `run_id` and provenance match the run; manifest counts of records and rejected lines |
| References | Every file referenced by a record or `files.jsonl` is stored in some container; a file stored twice is a warning |
| Full mode | SHA-256 of every stored file |

The record types are taken from the schemas: every schema whose `type` property is a constant defines one. New record types need no code change.

## Finding codes

Each finding has a stable code, a location and a message. Codes are used by the test vectors to state the expected result.

| Code | Level | Meaning |
| --- | --- | --- |
| `layout.not_a_directory`, `layout.missing`, `layout.name` | error | Package is not a directory; required part missing; invalid or case-colliding name |
| `layout.unexpected` | warning | Entry that is not part of the layout |
| `manifest.json`, `manifest.format`, `manifest.format_version` | error | Manifest unreadable; wrong `format`; unknown `format_version` |
| `manifest.schema`, `manifest.run_id` | error | Schema violation; duplicate `run_id` |
| `manifest.hash_chain.prev_hash`, `manifest.hash_chain.entry_hash` | error | Run hash chain broken |
| `container.missing`, `container.unlisted`, `container.duplicate`, `container.name` | error | Segment missing, not in the manifest, listed twice, badly named |
| `container.size`, `container.sha256` | error | Segment differs from the manifest |
| `container.zip`, `container.entry_read`, `container.entry_duplicate`, `container.entry_name`, `container.run_json` | error | ZIP unreadable; entry unreadable, duplicated, badly named; `run.json` missing |
| `container.local_header` | error | Local header missing or its name differs from the central directory |
| `container.partial`, `container.unknown_entry` | warning | Left-over `.partial` segment; unknown container entry |
| `run_json.json`, `run_json.schema`, `run_json.mismatch` | error | `run.json` invalid or different from the manifest entry |
| `jsonl.utf8`, `jsonl.json` | error | JSONL entry not UTF-8; line not a JSON object |
| `record.unknown_type`, `record.schema`, `record.host_fields` | error | Record type unknown; schema violation; host fields missing or invalid |
| `record.record_id`, `record.duplicate_id`, `record.run_id`, `record.provenance` | error | Wrong or duplicate `record_id`; `run_id` or provenance do not match the run |
| `record.device`, `files_line.device` | error | `device_id` of a record or `files.jsonl` line is not one of the run's devices, or missing although the run has several |
| `manifest.devices` | error | A run lists the same `device_id` twice, or a `parent_device_id` is not another device of the package |
| `files_line.schema`, `log.schema`, `rejected.schema` | error | Schema violation in the respective JSONL entry |
| `counts.records`, `counts.rejected` | error | Manifest counts differ from the containers |
| `reference.file_missing` | error | Referenced file not stored in any container |
| `file.stored_twice` | warning | Same content stored in more than one place |
| `file.read`, `file.sha256` | error | Full mode: stored file unreadable or wrong hash |
