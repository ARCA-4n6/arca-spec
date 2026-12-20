# ARCA example: LEAPP LAVA output -> ARCA package

Worked example for ARCA v0.1. All data is synthetic (phone numbers use the unassigned `+999` prefix).

## Contents

| Path | What it is |
| --- | --- |
| `make_synthetic_lava.py` | Writes a tiny LAVA output folder (`_lava_artifacts.db`, `_lava_data.lava`, `media/`) with 4 SMS rows for 3 messages (one message with two attachments, as two rows) and 2 call rows |
| `lava_to_arca.py` | Converter LAVA -> ARCA (example code, not production). Plays importer and host, then validates its own output with the reference validator |

Run (from this folder, Python 3.11+, dependencies from `requirements.txt` of the repository):

```
python make_synthetic_lava.py lava_synthetic
python lava_to_arca.py lava_synthetic example.arca
```

`lava_to_arca.py` prints the validation report of the package it wrote (full mode) and exits with 1 if the package is invalid. The test suite runs this end to end (`tests/test_lava_example.py`).

## LAVA facts used (checked against iLEAPP `scripts/lavafuncs.py`, commit 60c65f71, 2026-12-20, and the structure of a real ALEAPP LAVA file)

- `_lava_artifacts.db`: one table per artifact (sanitized function name, e.g. `sms`, `callhistory`), columns are sanitized header names.
- Column types are only in `_lava_data.lava` (`artifacts.<category>[].object_columns`). `datetime` columns are INTEGER (or REAL) Unix seconds in UTC, already converted by the LEAPP. The value the app stored (e.g. Cocoa nanoseconds in sms.db) is not in LAVA.
- Media: a `media` column holds a reference id -> `_lava_media_info` view -> `extraction_path` = `media/<sha1>.<ext>` relative to the LAVA folder, `source_path` = path on the device. `created_at` of a media item is processing time, not artifact time.
- `_file_path_list.sha256` is empty unless the LEAPP ran with hashing, so the converter hashes files itself.
- Some artifacts carry a per-row `source_file` column; others only an artifact-level `source_path` in `_lava_data.lava`.
- `_lava_data.lava` also carries `parser_info` (LEAPP name and version) and chat view hints (`data_views.conversation`).

Not yet re-checked against the iLEAPP source (taken from the first analysis of this example): iLEAPP's SMS artifact writes one row per attachment, and the rows of one message share `Message GUID` (column `message_guid`). Verify against iLEAPP `scripts/artifacts/sms.py` and note the commit here.

## Mapping decisions shown in the example

The LEAPPs' conversation view (key `data_views.conversation` in `_lava_data.lava`) already names which column plays which role in a chat. The importer uses it, so every chat artifact of the LEAPPs maps to `message` without per-app code. Fields outside the view (read/delivered times, service) stay in `raw` and can be added per artifact later.

| LAVA | ARCA |
| --- | --- |
| Any artifact with `data_views.conversation` (iLEAPP: 46 artifact files, ALEAPP: 54, incl. SMS, WhatsApp, Signal) | `message`, mapped generically by role: `textColumn` -> text, `timeColumn` -> time with role `message` (the view does not say whether it is the sent or received time), `directionColumn` = `directionSentValue` -> outgoing (no `directionColumn` -> `unknown`), `senderColumn` -> party `from`, `sentMessageLabelColumn` / `sentMessageStaticLabel` -> party `from` with `is_self` = true (device owner), `conversationDiscriminatorColumn` -> thread, `conversationLabelColumn` -> thread label, `mediaColumn` -> attachments |
| Rows of one message (artifact-specific: `MESSAGE_ID_COLUMN`, so far `sms` -> `message_guid`) | One `message` record: attachments of all rows in row order, duplicates removed; `attrs.source_message_id` = the message id; locator `table=<t>;<id column>=<id>`; `raw` = `{"lava_rows": [...]}` with every row and its LAVA rowid |
| Table `callhistory` | `call`; times `start`/`end`; direction `incoming`/`outgoing`, else `unknown`; number as party `to` (outgoing) or `from` (incoming); `duration_s` from `HH:MM:SS`; call type and answered flag as `x-lava.call_type`, `x-lava.answered` |
| Any other table | `other`; every `datetime` column becomes a timestamp with the column name as role |
| Every row | `raw` = complete LAVA row; locator `table=<t>;rowid=<n>` unless merged by a message id; provenance keeps LEAPP name/version and, as `x-lava.artifact`, `x-lava.category`, `x-lava.source_path`, the LAVA artifact, category and original device path |
| Timestamps | `encoding: unix_seconds`, with a note that the LEAPP already converted them |
| Invalid records | Validated against the record schemas before writing; invalid ones go to `rejected.jsonl` with the reason and are counted in the manifest (spec 8.5) |

Provenance chain: device file (e.g. `sms.db`) -> LEAPP -> `_lava_artifacts.db` (SHA-256 in manifest) -> ARCA record. `entry_hash` is computed over RFC 8785 canonical JSON.

## Open points found while building it

- Call history has no source row id in LAVA, so the locator is the LAVA rowid. Record ids of calls are therefore stable only for the same LAVA file. Messages merged by `message_guid` have a locator that survives a new LEAPP run.
- Which other conversation artifacts write one row per attachment, and which column identifies the message there, has to be checked per artifact against the LEAPP source before adding it to `MESSAGE_ID_COLUMN`.
- Original (pre-conversion) timestamps are lost in LAVA. If needed, the LEAPPs would have to store the raw value too; worth raising upstream.
