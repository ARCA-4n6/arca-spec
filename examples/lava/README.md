# ARCA example: LEAPP LAVA output -> ARCA package

Worked example for ARCA v0.1. All data is synthetic (phone numbers use the unassigned `+999` prefix).

## Contents

| Path | What it is |
| --- | --- |
| `make_synthetic_lava.py` | Writes a tiny LAVA output folder (`_lava_artifacts.db`, `_lava_data.lava`, `media/`) with 2 SMS rows (one with an image) and 2 call rows |
| `lava_synthetic/` | Its output: the input of the example |
| `lava_to_arca.py` | Minimal converter LAVA -> ARCA (example code, not production) |
| `example.arca/` | Resulting ARCA package |

Run: `python3 make_synthetic_lava.py lava_synthetic && python3 lava_to_arca.py lava_synthetic example.arca`

## LAVA facts used (checked against iLEAPP `scripts/lavafuncs.py`, commit 60c65f71, 2026-12-20, and the structure of a real ALEAPP LAVA file)

- `_lava_artifacts.db`: one table per artifact (sanitized function name, e.g. `sms`, `callhistory`), columns are sanitized header names.
- Column types are only in `_lava_data.lava` (`artifacts.<category>[].object_columns`). `datetime` columns are INTEGER (or REAL) Unix seconds in UTC, already converted by the LEAPP. The value the app stored (e.g. Cocoa nanoseconds in sms.db) is not in LAVA.
- Media: a `media` column holds a reference id -> `_lava_media_info` view -> `extraction_path` = `media/<sha1>.<ext>` relative to the LAVA folder, `source_path` = path on the device. `created_at` of a media item is processing time, not artifact time.
- `_file_path_list.sha256` is empty unless the LEAPP ran with hashing, so the converter hashes files itself.
- Some artifacts carry a per-row `source_file` column; others only an artifact-level `source_path` in `_lava_data.lava`.
- `_lava_data.lava` also carries `parser_info` (LEAPP name and version) and chat view hints (`data_views.conversation`).

## Mapping decisions shown in the example

The LEAPPs' conversation view (key `data_views.conversation` in `_lava_data.lava`) already names which column plays which role in a chat. The importer uses it, so every chat artifact of the LEAPPs maps to `message` without per-app code. Fields outside the view (read/delivered times, service, GUID) stay in `raw` and can be added per artifact later.

| LAVA | ARCA |
| --- | --- |
| Any artifact with `data_views.conversation` (iLEAPP: 46 artifact files, ALEAPP: 54, incl. SMS, WhatsApp, Signal) | `message`, mapped generically by role: `textColumn` -> text, `timeColumn` -> time with role `message` (the view does not say whether it is the sent or received time), `directionColumn` = `directionSentValue` -> outgoing (no `directionColumn` -> `unknown`), `senderColumn` -> party `from`, `sentMessageLabelColumn` / `sentMessageStaticLabel` -> party `from_self` (device owner), `conversationDiscriminatorColumn` -> thread, `conversationLabelColumn` -> thread label, `mediaColumn` -> attachments |
| Table `callhistory` | `call`; start/end time, direction, number, call type, duration |
| Any other table | `other`; every `datetime` column becomes a timestamp |
| Every row | `raw` = complete LAVA row; locator `table=<t>;rowid=<n>`; provenance keeps LEAPP name/version, LAVA artifact name and category, original device path |
| Timestamps | `encoding: unix_seconds`, with a note that the LEAPP already converted them |

Provenance chain: device file (e.g. `sms.db`) -> LEAPP -> `_lava_artifacts.db` (SHA-256 in manifest) -> ARCA record.

## Open points found while building it

- Message identity: iLEAPP's SMS artifact has one row per attachment, so a message with two attachments is two rows. A production importer should merge them by `message_guid` into one record with several files.
- Call history has no source row id in LAVA, so the locator is the LAVA rowid. Record ids are therefore stable only for the same LAVA file.
- Original (pre-conversion) timestamps are lost in LAVA. If needed, the LEAPPs would have to store the raw value too; worth raising upstream.
