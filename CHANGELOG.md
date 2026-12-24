# Changelog

## 0.1.0-draft (unreleased)

Not yet tagged. All changes go into this section until the first tag `v0.1.0-draft`.

### Specification

- Initial draft of the specification.
- Record type `message`: neutral time role `message` for a time the tool shows without saying whether it was sent or received; producers MUST NOT guess `sent`/`received` (section 5.4).
- The LEAPP conversation-view mapping in section 5.4 is an informative example, not normative.
- Section 5.2 refers to the generated field reference `spec/fields.md`.
- Time-based artifacts split into the record types `web_visit`, `app_usage` and `log_entry`; `event` keeps only what fits no specific type and gets a fixed category list (section 5.5). Value lists are [Proposal]. Example mappings from LEAPPs, EvtxECmd and journald, verified against their sources.
- Versioning rule: spec and schemas are released as one set with one version; unchanged schemas are carried forward and keep their own `version` (section 10).
- Schema validation of every line at commit is optional (section 8.5); the host only has to check that each line is a JSON object with `type` and `locator`. Conformance is checked separately with the validator.
- `index.sqlite` is optional and reduced to a position index (tables `run`, `file`, `record`: where each record line and each stored file is). Full-text search, identifier, party and time tables are left to readers (sections 2, 4, 5.1, 5.3).
- Devices are listed in the run entry (`devices`, section 3); one input can hold several devices (e.g. a case export covering two phones). A record or `files.jsonl` line names its device in `device_id`; optional with exactly one device, required with several. Plugins report the devices they find in `result.json`; the host checks `device_id` (section 8.5).
- Devices can carry `evidence_ref` (exhibit number, free text) and `parent_device_id` (e.g. SIM or memory card in a phone); lab-specific fields as `x-<producer>.<field>` (section 3).
- Export receipts (section 7): every export SHOULD write `arca-export-receipt.json` (what, from which runs, devices and evidence items, target format, who, when, output hashes), optionally with a record list; the same receipt is the payload of the new journal event `export.done`.
- Duplicate groups are delivered as derivations (section 6.4).
- Runs state a partial import in `selection` (section 3); export receipts use the same fields in `selection.criteria`.
- Incomplete items keep their type (section 5.2): `message`, `call`, `contact` and `location` no longer require a time, party, name or content; the validator warns instead. Files that the source names but does not deliver are listed in `missing_files[]`.

### Schemas

- Common definitions (`common.schema.json`) and record type `message`.
- Remaining record types: `call`, `contact`, `location`, `media`, `event`, `finding`, `other`.
- Manifest with run entry and hash chain fields, `run.json`, derivation, `files.jsonl` line, journal event, `plugin.toml`, job file, `result.json`, log line, `rejected.jsonl` line.
- Timestamp encoding registry `timestamp-encodings.json` with its schema [Proposal].
- Record types `web_visit`, `app_usage`, `log_entry`; `event` reworked (category list, time role `recorded`, `synced`/`source_device`).
- Every schema carries its own `version` (all `0.1.0`).
- `index.sql`: DDL of `index.sqlite` with all tables of section 5.1, the required indexes and the FTS5 table (section 5.3).
- `index.sql` reduced to the optional position index (`run`, `file`, `record` with segment, entry and line).
- `common.schema.json`: new definition `device` (`device_id`, `label`, `identifiers`), used by the run entry (`devices`), the job file and `result.json` (`devices`); records get the optional field `device_id`.
- `index.sql`: `record.device_id` and the required index `record(device_id, ts_utc)`.
- `export-receipt.schema.json` (new); `journal-event.schema.json`: kind `export.done` with target `export` and the receipt as payload; device definition: `evidence_ref`, `parent_device_id`.
- `common.schema.json`: new definition `selection`, used by the run entry.
- `message`, `call`, `contact`, `location`: minimum rules removed; `common.schema.json`: new definition `missing_file` and optional record field `missing_files`.

### Tools and examples

- Validator warning `run.partial` for runs with a `selection`.
- Validator warning `record.incomplete`, one per run, record type and missing part.
- Reference validator `tools/arca_validate` (CLI `arca-validate <package> [--full] [--json]`, exit code 0 = valid, 1 = invalid): layout and names, manifest schema and run hash chain (RFC 8785, own implementation), container size and SHA-256, every container entry against its schema, record ids, file references, index (local header name `files/<sha256>`, stored length), journal hash chains; full mode checks every stored file's SHA-256. Dependencies pinned in `requirements.txt`, listed in `DEPENDENCIES.md`.
- Validator: `index.sqlite` optional; checks the slim position index, and in full mode every indexed record position (`index.record_position`). JSONL entries are streamed instead of read into memory; record ids are kept as 16-byte values, so large packages fit in memory.
- Test vectors `valid-no-index`, `broken-index-record-position`, `valid-multi-device`, `broken-record-device` and `broken-device-parent`; every vector run lists its devices; `valid-full` has an `export.done` event.
- Validator checks `device_id` against the run's devices (`record.device`), duplicate device ids and unknown `parent_device_id` (`manifest.devices`) and in full mode the device in the index (`index.record_device`).
- Test vectors `tests/vectors/` (2 valid, 12 broken: hash chain, removed run, container hash, local header name, message schema, missing required fields, record id, index, journal, unknown format version), each with the expected validator result in quick and full mode. Generated deterministically by `tests/make_vectors.py` (`--check` detects outdated vectors).
- pytest suite in `tests/`: validator against every vector in quick and full mode, CLI exit codes and JSON report, RFC 8785 (including the RFC sample), schemas and the examples of the spec, timestamp encoding examples, `index.sql`, generated files up to date, LAVA example end to end. Runs offline. Dev dependencies pinned in `requirements-dev.txt`.
- `rpds-py` pin corrected to 2026.9.1, the latest version on PyPI.
- LAVA example: rows of one message are merged by the artifact's message id (iLEAPP SMS: `message_guid`) into one record with all attachments; `entry_hash` over RFC 8785; host fields, `x-lava.*` provenance, `duration_s` for calls, index per `index.sql`, invalid records to `rejected.jsonl`; the example validates its own output with the reference validator. Synthetic data now has a message with two attachments.
- Validator: schema errors of `anyOf`/`oneOf` rules name the failed alternatives instead of repeating the whole record.
- Field reference `spec/fields.md`, generated from the schemas by `tools/gen_field_docs.py`; it has no version of its own and shows the version of each schema. A GitHub workflow regenerates it on schema changes (push to `main`) and checks it on pull requests.
- Worked example LAVA -> ARCA with synthetic data. `timeColumn` maps to time role `message`; a conversation view without `directionColumn` gives `attrs.direction` = `unknown`.
