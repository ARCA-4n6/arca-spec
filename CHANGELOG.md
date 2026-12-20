# Changelog

## 0.1.0-draft (unreleased)

Not yet tagged. All changes go into this section until the first tag `v0.1.0-draft`.

### Specification

- Initial draft of the specification.
- Record type `message`: neutral time role `message` for a time the tool shows without saying whether it was sent or received; producers MUST NOT guess `sent`/`received` (section 5.4).
- The LEAPP conversation-view mapping in section 5.4 is an informative example, not normative.
- Section 5.2 refers to the generated field reference `spec/fields.md`.

### Schemas

- Common definitions (`common.schema.json`) and record type `message`.
- Remaining record types: `call`, `contact`, `location`, `media`, `event`, `finding`, `other`.
- Manifest with run entry and hash chain fields, `run.json`, derivation, `files.jsonl` line, journal event, `plugin.toml`, job file, `result.json`, log line, `rejected.jsonl` line.
- Timestamp encoding registry `timestamp-encodings.json` with its schema [Proposal].
- Every schema carries its own `version` (all `0.1.0`).

### Tools and examples

- Field reference `spec/fields.md`, generated from the schemas by `tools/gen_field_docs.py`; it has no version of its own and shows the version of each schema. A GitHub workflow regenerates it on schema changes (push to `main`) and checks it on pull requests.
- Worked example LAVA -> ARCA with synthetic data. `timeColumn` maps to time role `message`; a conversation view without `directionColumn` gives `attrs.direction` = `unknown`.
