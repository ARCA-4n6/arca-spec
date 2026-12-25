# ARCA Specification v0.1

**Artifact Records and Case Archive**: an open format for storing and exchanging the results of forensic tools as one case.

Draft, 2026-12-20

## 1. Status and scope

Draft v0.1, not yet published. ARCA defines how the results of different forensic tools are stored together as one case package and exchanged between applications, without losing the original data or its provenance.

**Goals.** One normalized model for common artifact types (messages, calls, contacts, locations, media, web visits, app usage, log entries, events, findings), so that any application can search, correlate and present results from any tool. The original record always stays next to the normalized one.

**In scope:** package layout, manifest, file containers, optional position index, core record types, provenance, record IDs, timestamps, duplicates, journal (annotations and release), plugin contract, mapping files, conformance.

**Out of scope:** user interfaces, user management and access control, parsing of raw device data (ARCA stores tool results, it does not replace parsers), decryption.

**Terms.** A *host* is an application that creates, reads or updates ARCA packages. A *plugin* is a separate program the host runs to import, transform or export data. A *run* is one execution of one plugin and the unit of immutability.

**Conventions.** MUST, SHOULD and MAY as in RFC 2119. Items tagged **\[Proposal\]** are not yet confirmed. Times are UTC unless stated. Hashes are lowercase hex.

**License.** Specification text and JSON Schemas under CC BY 4.0; reference code, examples and test vectors under Apache-2.0. Implementations of any license, including closed source, are explicitly welcome.

## 2. Package layout

An ARCA package is a directory with a small, fixed number of files. Containers and journal are the source of truth. The optional position index MUST be rebuildable from them.

```
<name>.arca/
  manifest.json            # package identity, runs, hashes of every container
  index.sqlite             # optional: positions of records and files (section 5.1)
  containers/
    r-<run_id>-000.zip     # ZIP64, one or more segments per run, closed after writing
    r-<run_id>-001.zip
  journal/
    <writer_id>.jsonl      # annotations and releases, append-only, one file per writer
  ext/
    <vendor>/              # optional, implementation-specific; readers MAY ignore it
```

| Part | Changes after creation | Rebuildable |
| --- | --- | --- |
| `manifest.json` | New run entries appended only | No, but every entry is verifiable |
| `containers/*.zip` | Never | No (source of truth) |
| `index.sqlite` (optional) | New rows per run; MAY be rebuilt or removed | Yes, from containers |
| `journal/*.jsonl` | Append only | No (source of truth) |
| `ext/<vendor>/` | Implementation-defined | Implementation-defined |

A damaged or tampered index can therefore be detected, rebuilt or dropped, while the evidence (containers) and the analysts’ work (journal) are only ever appended.

Names inside the package MUST be ASCII, MUST NOT depend on case sensitivity and MUST be valid on NTFS, ext4 and exFAT. Paths inside the package are relative and use `/`. A package MAY be transported as a single ZIP of the directory.

## 3. Manifest

`manifest.json` identifies the package and lists every run with the hashes needed to verify it.

```json
{
  "format": "arca",
  "format_version": "0.1",
  "package_id": "0193f4b2-6c1e-7a3d-9f20-5b8e2c1d4a77",
  "title": "Synthetic test case 01",
  "created_utc": "2026-12-20T17:00:00Z",
  "origin": null,
  "runs": [
    {
      "run_id": "0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e",
      "kind": "import",
      "plugin": {"name": "example-importer", "version": "0.1.0"},
      "tool": {"name": "ExampleTool", "version": "<as reported by the input>"},
      "host": {"name": "<host application>", "version": "<version>"},
      "started_utc": "2026-12-20T17:01:00Z",
      "finished_utc": "2026-12-20T17:09:30Z",
      "operator": "analyst01",
      "devices": [{"device_id": "dev-01", "label": "Phone A", "identifiers": {"imei": "<as reported>"},
                   "evidence_ref": "<exhibit number>", "parent_device_id": null}],
      "inputs": [{"name": "export.db", "size": 104857600, "sha256": "...", "md5": null, "sha1": null}],
      "containers": [{"name": "containers/r-0193f4b3-000.zip", "size": 3758096384, "sha256": "..."}],
      "counts": {"records": 1250000, "files": 84000, "rejected": 12},
      "prev_hash": null,
      "entry_hash": "<sha256 over this entry without entry_hash, canonical JSON>"
    }
  ],
  "signatures": []
}
```

- `package_id`, `run_id`: UUIDv7 **\[Proposal\]**.
- Runs form a hash chain via `prev_hash` and `entry_hash`; a removed or altered run is detectable. Canonical JSON = RFC 8785 (JCS) **\[Proposal\]**.
- `devices`: the devices or data sources in the run's input (`device_id`, optional `label` and `identifiers`), each `device_id` once; empty when the run has none (e.g. a worker run). One input can hold several devices, for example one case export that covers two phones. Whether several extractions of one item are one device or several is the importer's documented choice. The host takes the list from `result.json` if the plugin reports one, otherwise the job's device (section 8).
- `evidence_ref` (optional) is the exhibit or evidence item number in the lab's own scheme, as free text; it links everything read from the device, and every export of it (section 7), back to the seized item. `parent_device_id` (optional) names a device of the package this one belongs to, for example a SIM card or memory card in a phone; without it a device stands on its own. Which way a lab records such media is its own choice. Lab-specific fields go into `x-<producer>.<field>`.
- A record names its device in `device_id`. If the run has exactly one device, `device_id` MAY be omitted and the record belongs to that device. If the run has several, every record MUST carry a `device_id` from the list. If the run has none, records MUST NOT carry one. The same rules apply to `files.jsonl` lines (a file name belongs to a device, for example a memory card). A plugin MUST NOT guess the device. If the input does not assign some records to a device, the plugin lists an extra device for them (for example with the label `unassigned`) and says so in its log **\[Proposal\]**.
- `selection` (optional) is set if the run took only a part of its input, for example only messages or only one app: `types`, `apps`, `artifacts`, the names they were compared with, and how many records were left out (`records_left_out`, `records_without_app`). Absent or `null` means that everything the plugin supports was taken. A host that filters MUST set it, and a reader MUST show that such a run is incomplete. Records keep the same IDs with and without a selection, so a full import of the same input goes into a new package, not into a second run. An app is matched by whole names; records that name no app are left out and counted, never guessed.
- Input hashes: SHA-256 is mandatory; MD5 and SHA-1 only when supplied, for comparison with tool reports.
- `signatures`: detached signatures over the latest `entry_hash` (algorithm and key identifier per entry) **\[Proposal\]**. Readers MUST verify the chain and SHOULD verify container hashes; full verification MAY run in the background.
- `origin`: for a package derived from another (e.g. a released subset), the source `package_id` and its latest `entry_hash`, so records can be traced and journals merged back.

## 4. Containers (ZIP64)

Each run writes its files and output into one or more standard ZIP64 archives. Every segment is a complete, independent ZIP file (no split or spanned archives), so any ZIP tool can list and extract it.

| Entry | Content | Compression |
| --- | --- | --- |
| `run.json` | The run’s manifest entry (without container hashes) | Deflate |
| `records.jsonl` | Records (MAY be split into `records-NNN.jsonl`) | Deflate |
| `derivations.jsonl` | Derived results that are not files | Deflate |
| `files/<sha256>` | File content, byte-identical to the source | Stored (method 0) **\[Proposal\]** |
| `files.jsonl` | Names, original paths, file system times per file | Deflate |
| `log.jsonl`, `rejected.jsonl` | Plugin log, rejected lines with reason | Deflate |

1. **Write once.** A segment is written under a name ending in `.partial`, flushed, hashed and renamed; only then is the run added to the manifest. A crashed run leaves no valid segment and no manifest entry.
2. **Deduplication.** A file whose SHA-256 is already in an earlier container of the package is not stored again.
3. **Segment size.** Writers SHOULD keep segments at or below 3.5 GiB **\[Proposal\]** so they fit FAT32 media. A single larger file gets its own segment.
4. **Fast access.** A reader finds a file through the central directory of its segment, or through the optional position index (section 5.1), which stores the segment, the offset of the local file header and the stored length, so that reading needs one seek and one read. Readers MUST check that the local header name equals `files/<sha256>`.
5. **Stored, not compressed.** Media are usually compressed already; storing keeps random access (video seeking) trivial. Text-like files MAY be deflated.
6. **Verification.** Segment hashes are in the manifest; per-file SHA-256 SHOULD be checked during full verification.

## 5. Position index and core record types

### 5.1 Position index (optional)

The containers hold everything a reader needs. A package MAY additionally contain `index.sqlite`, a position index that says where each record line and each stored file is, so that a reader can open a large package without scanning every segment first. Its DDL is `schemas/0.1/index.sql`.

| Table | Key | Purpose |
| --- | --- | --- |
| `run` | `run_id` | Runs covered by the index, with their `entry_hash` |
| `file` | `sha256` | Size, MIME type, segment, header offset, stored length, compression method |
| `record` | `record_id` | Type, run, device, primary time (`ts_utc`), segment, container entry and line number of the record |

- The index is derived data. It MUST be rebuildable from the containers and the manifest, and a reader MUST NOT treat it as evidence.
- If present, it MUST cover every run of the manifest, every stored file and every record. The validator checks this (section 10).
- A host MAY leave it out, for example when the package is only an exchange step between two tools. A reader that finds no index builds what it needs from the containers.
- Search is not part of ARCA: full-text indexes, identifier and party tables and any other views are built by the reader for its own needs.

### 5.2 Core record types

Every record MUST have a type, provenance and `raw`. Further required fields are minimal because sources differ widely.

`raw` holds the complete original record as delivered, including every unmapped field. Nothing is lost by normalization, and unmapped fields stay available to every reader.

| Type | Required (besides provenance and raw) | Typical optional fields | Examples |
| --- | --- | --- | --- |
| `message` | Direction (`unknown` allowed) | Time, thread, parties, body, attachments, service, read state, deleted flag | Chats, SMS, e-mail (service `email`) |
| `call` | Nothing further | Time, parties, direction, duration, service, status | Phone and VoIP calls |
| `contact` | Nothing further | Name, identifiers, organization, notes, source app | Address books, app contacts |
| `location` | Latitude, longitude (WGS 84) | Time, accuracy, altitude, source of fix | GPS, Wi-Fi, EXIF |
| `media` | One file (`files[]` role `self`) | Capture time, camera, location | Photos, videos, audio, documents |
| `web_visit` | Time, URL, scope (`visit` or `url`) | Title, browser, profile, counts, transition, referrer | Browser and web view history |
| `app_usage` | Time, app, activity | Duration, launch count, component, user, source device | knowledgeC, Biome, Screen Time, usagestats, Digital Wellbeing |
| `log_entry` | Time, log format | Level, event id, provider, channel, process, user | EVTX, systemd journal, Apple unified log, syslog, logcat |
| `event` | Time, category | Subject, state, value, app, user | Screen lock, power, connectivity, notifications, web searches, downloads |
| `finding` | Category, short text | Confidence, linked records and files | Crypto hits, keyword hits, rule matches |
| `other` | Nothing further | Anything | Tables without a better type |

**Incomplete records.** Real sources hold incomplete items: a deleted message without its text, a call with a withheld number, a saved place without a time. The type says what the item is, not how complete it is. A producer MUST NOT store such an item under another type because something is missing, and MUST NOT fill the gap with a placeholder. The validator reports the following as warning `record.incomplete`, counted per run; the package stays valid:

| Type | Reported when |
| --- | --- |
| `message` | Neither a time nor a thread id; or no text, file or missing file, unless `kind` is `system`, `call_event`, `location` or `contact` |
| `call` | No time; no party |
| `contact` | Neither a name nor an identifier |
| `location` | No time |

**Missing files.** If the source names a file for a record but does not deliver its content, the record lists it in `missing_files[]` with its `role` (as in `files[]`), a `reason` and what the source says about it: `name`, `original_path`, `url`, `mime`, `size`, `sha256`. `files[]` holds only files that are in the package.

| `reason` | Meaning |
| --- | --- |
| `not_in_source` | The input names the file but does not contain it |
| `remote_only` | The input has only a URL. The URL is never fetched |
| `unreadable` | The content is in the input but cannot be read |
| `unknown` | The input does not say |

**App of a record.** `attrs.app` holds the bundle or package id, `attrs.app_name` the display name as the source or the tool names it. A producer fills what the source states and MUST NOT derive one from the other. If a tool names a log or database as the source of an entry (e.g. knowledgeC), that is not the app. Both fields make it possible to select the data of one app without knowing the tool it came from (section 8.6).

Type-specific fields live in `attrs`, defined by one JSON Schema per type. Producers MAY add fields under a namespace `x-<producer>.<field>`; readers keep and index them without interpreting them. Every mapping of a tool field to a core field MUST be documented by the producer, because fields such as “deleted”, “read” or “direction” are not defined identically across tools.

The field reference [`fields.md`](fields.md) lists every field of every schema, which fields are required, which values are allowed, and the version of each schema. It is generated from the JSON Schemas in `schemas/0.1/`.

### 5.3 SQLite settings for the position index

- Closed packages SHOULD be opened with `mode=ro`, and with `immutable=1` on read-only or network media **\[Proposal\]**.
- Required indexes: `record(type, ts_utc)`, `record(run_id)`, `record(device_id, ts_utc)`.

### 5.4 Record type `message`

One message in any messaging service or e-mail. One record per message, not per attachment: a message with three attachments is one record with three file references. JSON Schema: `message.schema.json`.

**Required:** `type`, `locator`, `raw`, `attrs.direction`. A message without a time and thread, or without any content, stays a `message` and is reported as incomplete (section 5.2).

| Field | Values | Meaning |
| --- | --- | --- |
| `times[].role` | `message`, `sent`, `received`, `read`, `delivered`, `played`, `edited`, `deleted`, `expires`, or `x-...` | Which moment the timestamp describes. `message` = the time the tool shows for the message without saying which moment it is; a producer MUST NOT turn it into `sent` or `received` by guessing |
| `parties[].role` | `from`, `to`, `cc`, `bcc`, `mentioned`, or `x-...` | Role of the identifier in this message |
| `parties[].kind` | `phone`, `email`, `user_id`, `handle`, `name`, `other` | What the value is |
| `parties[].is_self` | true, false, null | The identifier belongs to the device owner or account owner; null = unknown |
| `text` | string or null | Message body as delivered by the tool |
| `files[].role`, `missing_files[].role` | `attachment`, `thumbnail`, `voice_note`, `sticker`, `avatar` | Role of the file |
| `attrs.direction` | `incoming`, `outgoing`, `unknown` | From the device owner’s point of view |
| `attrs.service` | lowercase name, e.g. `sms`, `mms`, `rcs`, `imessage`, `whatsapp`, `signal`, `telegram`, `email` | Transport or service |
| `attrs.app` | bundle or package id | App that stored the message |
| `attrs.app_name` | display name, e.g. `WhatsApp` | The same app as the source or the tool names it |
| `attrs.kind` | `text`, `media`, `location`, `contact`, `call_event`, `system`, `other` | Nature of the message |
| `attrs.thread` | `{id, label, is_group}` | Conversation the message belongs to; `id` is unique within the source |
| `attrs.source_message_id` | string | The app’s own message id (e.g. GUID) |
| `attrs.reply_to` | string | `source_message_id` of the message replied to |
| `attrs.status` | `draft`, `pending`, `sent`, `delivered`, `read`, `failed`, `unknown` | Delivery state as stored |
| `attrs.deleted`, `attrs.deleted_how` | bool; string such as `recoverable`, `carved`, `wal` | Deletion state and how the tool found it |
| `attrs.edited`, `attrs.forwarded` | bool | Flags as stored |
| `attrs.subject` | string | E-mail subject |
| `attrs.source_artifact` | string | Name of the tool’s artifact |

All `attrs` beyond these MUST use the `x-<producer>.<field>` namespace. Values that the source does not state stay null; a producer MUST NOT infer `direction`, `is_self` or `deleted` without saying so in its mapping documentation.

**Example mapping (informative, not normative): LEAPP conversation view** (`data_views.conversation` in `_lava_data.lava`, verified against iLEAPP and ALEAPP code, 2026-12-20). It shows that the `message` type covers every role of the view; it is a valid mapping, but importers may refine it per artifact (e.g. take read/delivered times from `raw`).

| LEAPP role | ARCA |
| --- | --- |
| `textColumn` | `text` |
| `timeColumn` | `times[]` with role `message` (the view does not say which moment it is) |
| `directionColumn` = `directionSentValue` | `attrs.direction` = `outgoing`, else `incoming`; no `directionColumn` in the view: `unknown` |
| `senderColumn` | party `from` (incoming) |
| `sentMessageLabelColumn` or `sentMessageStaticLabel` | party `from` with `is_self` = true (outgoing) |
| `conversationDiscriminatorColumn` | `attrs.thread.id` |
| `conversationLabelColumn` | `attrs.thread.label` |
| `mediaColumn` | `files[]` with role `attachment` |

The view does not name recipients, read or delivery times, service or message ids; those stay in `raw` until an artifact-specific mapping adds them.

### 5.5 Time-based record types: `web_visit`, `app_usage`, `log_entry`, `event`

Time-based artifacts are split into specific types, so that each has required fields a reader can rely on. `event` takes only what fits no specific type. JSON Schemas: `web_visit.schema.json`, `app_usage.schema.json`, `log_entry.schema.json`, `event.schema.json`; all fields in [`fields.md`](fields.md). The value lists of `scope`, `activity`, `log_format`, `level` and `category` are **\[Proposal\]**.

**Common to all four.** At least one timestamp. Time role `recorded` = when the source wrote the entry (e.g. knowledgeC `ZCREATIONDATE`, Biome SEGB timestamp), as opposed to when the activity happened. `attrs.synced` and `attrs.source_device` mark entries that the source says came from another device (e.g. Safari history origin, knowledgeC `Source Device ID`, Biome sync origin); a reader MUST NOT attribute such entries to the examined device without checking them.

**`web_visit`.** `attrs.scope` says what one record stands for: `visit` = one single visit (Chromium `visits`, Firefox `moz_historyvisits`, Safari `history_visits`), `url` = one history entry per URL with counters and the last visit time (Chromium `urls`, Firefox `moz_places`). A `url` record is not a visit; its time role is `last_visited`. `attrs.transition` keeps the transition or visit type as stored, because browsers define it differently.

**`app_usage`.** `attrs.activity`: `in_focus` (an interval of use, requires a `start` time), `launch`, `foreground`, `background`, `stop`, `visible` (single state changes), `summary` (usage aggregated over `attrs.period`, requires `duration_s` or `launch_count`), `other`. `attrs.activity_as_stored` keeps the source value (e.g. `MOVE_TO_FOREGROUND`).

**`log_entry`.** `text` holds the message as stored or rendered. `attrs.description` is an interpretation added by the tool (e.g. EvtxECmd `MapDescription`) and is kept apart from the log content. `attrs.level` is normalized; the producer MUST document its level mapping and keep `level_as_stored`.

**`event`.** `attrs.category` from a fixed list, or `x-<producer>.<name>`. `subject`, `state_as_stored` and `value` describe what happened, as stored.

**Example mappings (informative, not normative).** Field names verified on 2026-12-20 against iLEAPP (commit 60c65f7), ALEAPP (commit 6ee9fca), EvtxECmd (`evtx` commit d1364c1, `EventRecord.cs`) and the systemd journal field documentation (`man/systemd.journal-fields.xml`).

| Source | ARCA |
| --- | --- |
| LEAPP Chromium – Web Visits: Visit Timestamp, URL, Title, Duration, Transition (As Stored), From Visit URL | `web_visit`, scope `visit`, role `visited`; `duration_s`, `transition`, `from_url` |
| LEAPP Chromium – Web History: Last Visit Time, URL, Title, Visit Count, Typed Count, Hidden | `web_visit`, scope `url`, role `last_visited`; `visit_count`, `typed_count`, `hidden` |
| iLEAPP Safari Browser – History: Visit Timestamp, Title, URL, Visit Count, Redirect Source/Destination, Visit ID, Origin (as stored), Profile | `web_visit`, scope `visit`; `source_visit_id`, `from_visit_id`, `redirect_to_visit_id`, `profile`; origin to `synced` only as documented by the producer |
| iLEAPP knowledgeC – Application In Focus: Start Time, End Time, Time Added, Application | `app_usage`, activity `in_focus`, roles `start`, `end`, `recorded` |
| iLEAPP Biome – In Focus: SEGB Timestamp, Absolute Timestamp, Bundle ID, Starting, Launch Reason, Sync Origin | `app_usage`; `launch_reason`, `source_device`/`synced` from the sync origin |
| ALEAPP Digital Wellbeing – Events: Timestamp, Package Name, Event Type, Android User | `app_usage`, activity from the event type, `activity_as_stored`, `user` |
| ALEAPP Usage Stats: Time Active, App Launch Count, Package, Event Type, Class | `app_usage`, activity `summary` or a state change by row kind; `duration_s`, `launch_count`, `component` |
| EvtxECmd CSV: TimeCreated, EventId, Level, Provider, Channel, Computer, ProcessId, ThreadId, UserId, UserName, EventRecordId, MapDescription, Recovered/HiddenRecord | `log_entry`, format `evtx`, role `logged`; `event_id`, `level_as_stored`, `provider`, `channel`, `host`, `process`, `user_id`, `user_name`, `record_number`, `description`, `recovered` |
| journald: `__REALTIME_TIMESTAMP`, `_SOURCE_REALTIME_TIMESTAMP`, `MESSAGE`, `PRIORITY`, `MESSAGE_ID`, `SYSLOG_IDENTIFIER`, `_PID`, `_COMM`, `_EXE`, `_UID`, `_HOSTNAME`, `_BOOT_ID`, `__SEQNUM` | `log_entry`, format `journald`; roles `logged` and `occurred`; `text`, `level`, `event_id`, `provider`, `process`, `user_id`, `host`, `boot_id`, `record_number` |
| iLEAPP knowledgeC – Device Lock Status / Battery Percentage | `event`, category `device_state` / `power`; `state_as_stored` / `value` |

## 6. Provenance, IDs, timestamps, duplicates

### 6.1 Provenance

| Field | Meaning | Example |
| --- | --- | --- |
| `source_sha256` | Hash of the input file the record was read from | `9f86d0...` |
| `locator` | Position in that input, scheme defined per plugin | `table=messages;rowid=4711`, `xpath=/report/...[12]`, `offset=1048576` |
| `tool`, `tool_version` | Tool that produced the input, as reported by the input |  |
| `plugin`, `plugin_version` | Plugin that read it | `example-importer 0.1.0` |
| `run_id` | Run that committed it | UUIDv7 |

Every record and every file name MUST carry these fields. A record read from a preprocessed file (e.g. decrypted) points to that file, whose provenance points to the original input and the preprocess step; the chain always ends at an original input.

### 6.2 Record IDs

`record_id` = first 32 hex characters (128 bit) of SHA-256 over `source_sha256 \x00 locator \x00 type` **\[Proposal\]**. Re-importing the same input with the same locator scheme yields the same IDs, so journal entries stay attached. A plugin that changes its locator scheme MUST bump its major version (the minor version while the major version is 0) and SHOULD ship a mapping from old to new locators.

### 6.3 Timestamps

Every timestamp is an object; the normalized value never replaces the original.

```json
{"role": "sent", "raw": "694287600", "encoding": "apple_cocoa_seconds",
 "utc": "2023-01-01T17:40:00Z", "tz_assumed": "UTC", "precision": "s", "source_note": null}
```

- `encoding` from a registered list (Unix s/ms/µs/ns, Apple Cocoa, Windows FILETIME, WebKit, ISO 8601 text, local text with pattern, ...) **\[Proposal\]**. Unknown encodings keep `raw` and leave `utc` empty.
- `utc` is computed by the host from `raw` and `encoding`, so conversion is consistent across plugins **\[Proposal\]**.
- `tz_assumed` states the zone applied to local-time values. A correction is a new derivation; it never overwrites.
- If a value is a local time and the source does not state its zone, and no zone is applied, `tz_assumed` MUST be `unknown`. `unknown` is a fixed word, not the name of a zone; `utc` is then null or absent. A reader MUST NOT treat such a time as UTC. Null or absent means only that no zone was assumed, for example because the value itself fixes the moment.
- A reader, or the optional position index (`record.ts_utc`), MAY copy one chosen timestamp for sorting only.

### 6.4 Duplicates

The same item from two sources stays two records. Grouping is a derivation: a named, versioned rule assigns records to a duplicate group, delivered like any other derivation (`derivations.jsonl`). Groups can be recomputed with a new rule version without touching records.

## 7. Journal, release and visibility

Tags, comments, bookmarks, review states and releases are events in an append-only journal, kept apart from the evidence. Any host can merge journals from other copies of the same package.

```json
{"event_id": "0193f4c0-...", "package_id": "0193f4b2-...", "writer_id": "ws-analyst01-3f2a",
 "seq": 42, "author": "analyst01", "ts_utc": "2026-12-20T18:02:11Z",
 "kind": "tag.add", "target": {"record": "5d41402abc4b2a76b9719d911017c592"},
 "payload": {"tag": "relevant"}, "visibility": "all",
 "prev_hash": "...", "hash": "..."}
```

- **One file per writer.** Each host instance has a `writer_id` and writes only `journal/<writer_id>.jsonl`.
- **Hash chain per writer.** `hash` = SHA-256 over the canonical event without `hash`; `prev_hash` links to the writer’s previous event.
- **Merge = union** by `event_id`. Nothing is overwritten.
- **State is computed** by replaying events in `ts_utc` order, ties broken by `writer_id` and `seq`. Conflicting changes all remain in the history.
- **Event kinds:** `tag.add`, `tag.remove`, `comment.add`, `comment.edit`, `comment.delete` (tombstone, text stays in history), `bookmark.add`, `bookmark.remove`, `review.set`, `release.set`, `release.revoke`, `export.done`.
- **Targets:** a record, a file (`sha256`), a derivation, a time range on a media file, and for releases also a run, a device, a record type within a device, or a saved filter **\[Proposal\]**; for `export.done` the `receipt_id` of the export.

**Release.** A release marks content as ready for a wider audience (e.g. from forensic analysts to investigators). The released set is computed from `release.*` events like any other journal state, so every release is attributable and reversible and the data itself is not copied or changed. How a host enforces who sees what is out of scope.

**Visibility.** `visibility` is `restricted` or `all` **\[Proposal\]**. Restricted events (e.g. analysts’ working notes) are kept out of released views and derived packages.

**Export receipts.** Every export from a package into another format (e.g. LAVA) or to another party SHOULD produce an export receipt (`export-receipt.schema.json`), so that exported data can be traced back to the seized items without manual work:

- **Content:** what was exported (number of records and files, how they were selected, optionally a list of the record IDs), from which runs and devices with their `evidence_ref` and input hashes, the target format, the exporting tool, the operator, the time, the package state (`entry_hash` of the last run) and the size and SHA-256 of every output file.
- **Where:** the receipt is written next to the export output as `arca-export-receipt.json`, with the record list as `arca-export-records.txt` (sorted record IDs, one per line, referenced by its SHA-256). The same receipt is the payload of an `export.done` journal event in the package, target `{"export": "<receipt_id>"}`, so the package itself shows what left it.
- **Systems around it:** a case management or evidence tracking system can read the receipt as it is. ARCA defines only the receipt; organisation-specific fields (e.g. a case number) go into `x-<producer>.<field>`.

**Derived packages.** A package containing only released content is a new package with `origin` set (section 3). It keeps the original `run_id`s, record IDs and file hashes, so its journal can be merged back into the origin.

## 8. Plugin interface

A plugin is a separate executable process. The host hands it a job file and an empty output directory; the plugin writes JSONL and files there and exits. The host checks the output (section 8.5) and commits it as a run. A plugin never opens the package.

### 8.1 Plugin kinds

| Kind | Input | Output |
| --- | --- | --- |
| `preprocess` | One file | One or more files plus log |
| `importer` | Files of a source | `records.jsonl`, `files/`, `files.jsonl` |
| `mapping` | CSV or JSON plus a mapping file (section 9) | `records.jsonl`, run by a generic mapping importer |
| `worker` | Records or files selected by the host | `derivations.jsonl`, `files/` |
| `exporter` | A read-only view of the package or a selection | Export files |

### 8.2 Plugin manifest (`plugin.toml`)

```toml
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
gpu = "none"          # none | optional | required
memory_mb = 2048
timeout_s = 0         # 0 = no limit
```

### 8.3 Job file

The host starts `<entrypoint> run --job <path>/job.json`.

```json
{"arca": "0.1", "job_id": "0193f4b3-...", "kind": "importer",
 "inputs": [{"path": "/work/in/export.db", "sha256": "...", "size": 104857600}],
 "params": {}, "device": {"device_id": "dev-01", "label": "Phone A"},
 "output_dir": "/work/job-0193f4b3/out", "temp_dir": "/work/job-0193f4b3/tmp"}
```

### 8.4 Output directory

| File | Required | Content |
| --- | --- | --- |
| `result.json` | Yes | `status` (ok, partial, failed), counts, tool name and version found in the input, optionally the devices found in the input (section 3) |
| `records.jsonl` | Importer, mapping | One record per line |
| `derivations.jsonl` | Worker | Target, kind, model, version, params, confidence, result |
| `files/<sha256>` + `files.jsonl` | If files are delivered | Content named by SHA-256; names, paths, times, MIME type |
| `log.jsonl` | Yes | `{"ts_utc", "level", "msg", "progress"}` |

```json
{"type": "message", "locator": "table=sms;rowid=4711",
 "times": [{"role": "sent", "raw": "694287600", "encoding": "apple_cocoa_seconds", "tz_assumed": "UTC"}],
 "parties": [{"role": "from", "kind": "phone", "value": "+999 0000001"}],
 "text": "Synthetic test message", "attrs": {"service": "sms", "direction": "incoming"},
 "files": [], "raw": {"rowid": 4711, "date": 694287600, "text": "Synthetic test message"}}
```

The host adds `record_id`, `run_id` and the remaining provenance.

### 8.5 Rules

- Plugins MUST NOT access the network, write outside `output_dir` and `temp_dir`, or modify inputs.
- Output MUST be deterministic for the same input and plugin version, apart from log timestamps.
- Exit code 0 = finished (see `result.json`), 1 = failed, 2 = invalid job. Partial output of a cancelled job is discarded.
- The host MUST check that every line is a JSON object with `type` and `locator`, because it needs both for the record ID (section 6.2). Lines that fail this check go to `rejected.jsonl` with the reason and are counted in the manifest, never dropped silently.
- The host MUST check `device_id` in records and `files.jsonl` lines against the run's devices (section 3). Lines that fail go to `rejected.jsonl` the same way.
- Validating every line against the JSON Schemas at commit is OPTIONAL. A host that does validate MUST handle invalid lines the same way (`rejected.jsonl`, counted). Whether a package conforms is checked separately with the validator (section 10), at any time, for example before a package is handed over.

### 8.6 Importers and exporters are independent

ARCA sits between tools so that a change in one tool's format is handled in one place: the adapters of that tool. Adapters of all other tools keep working unchanged. This holds only if importers and exporters meet in the common fields and nowhere else.

**Importers**

- An importer MUST put information into a common field if one fits. A field `x-<producer>.<field>` is for what has no common field, or for keeping the value as stored next to the normalized one.
- When a source delivers the same information in a new form (e.g. a database instead of an XML report), the importer SHOULD produce the same common fields as before. If its locators change, section 6.2 applies.

**Exporters**

- An exporter MUST produce its output from the common fields. It MUST NOT need, or read a meaning into, `x-<producer>.<field>` fields or the content of `raw`.
- It MAY pass both on as they are, for example into a column with further attributes, and MAY show a time whose role is an `x-` role, together with that role. If a record has times with a common role and times with an `x-` role, the exporter MUST use the one with the common role as the main time.
- **Exception, same tool:** an exporter MAY use `x-` fields and `raw` of records that came from the format it writes (e.g. UFDR to ARCA to UFDR), to restore them more completely. It MUST check the content of each such record before using it this way. The run's `plugin` and `tool` MAY serve as a hint but are not sufficient, because other importers can read the same format. It MUST fall back to the common fields if the expected structure is missing, and MUST document what it restores this way.
- If an exporter needs information that is only in an `x-` field of another tool, that is a gap in the common model. It is closed in the specification and the importer, not in the exporter.

## 9. Mapping files (TOML)

A mapping file turns a CSV or JSON table into records without code. It is declarative only, so a mapping can be reviewed and trusted like data.

```toml
[mapping]
name = "example-chat-export"
version = "1.0.0"
arca = "0.1"
tool = { name = "ExampleTool", versions = [">=2.0,<3.0"] }

[input]
format = "csv"                    # csv | json | jsonl
encoding = "utf-8"
delimiter = ","
header = true
require_columns = ["Timestamp", "Sender", "Body"]

[record]
type = "message"
locator = "row={row_number}"
text = "Body"

[[record.times]]
role = "sent"
column = "Timestamp"
encoding = "text"
pattern = "%Y-%m-%d %H:%M:%S"
tz_assumed = "UTC"

[[record.parties]]
role = "from"
kind = "phone"
column = "Sender"

[record.attrs]
service = { const = "example-chat" }
direction = { column = "Direction", map = { "in" = "incoming", "out" = "outgoing" } }
```

- **Operations:** `column`, `const`, `map`, `split`, `when` (equals, empty, not empty on one column) **\[Proposal\]**. No scripts, no free expressions.
- **Every source column goes to `raw`,** mapped or not.
- **Version guard:** `require_columns` and `tool.versions` make the importer refuse non-matching files instead of producing wrong records. Mappings for third-party tools MUST be verified against real output files or documentation before publication.
- Mappings are versioned like plugins and can be shared independently, e.g. in a public mapping collection.

## 10. Conformance, schemas, test vectors

ARCA is published with everything another tool needs to implement it without reading any host’s code.

| Deliverable | Content |
| --- | --- |
| JSON Schemas | Manifest, run, record (per core type), timestamp, derivation, journal event, export receipt, plugin manifest, job, result |
| SQL schema | DDL of the optional position index `index.sqlite`, including required indexes |
| Test vectors | Small synthetic packages, valid and deliberately broken (bad hash chain, wrong local header, rejected lines), with expected validator output |
| Reference validator | Command-line tool that checks a package: structure, schemas, hash chains, container hashes. It is the separate verification step of section 8.5 |
| Reference reader | Minimal library to open a package and read records and files |

Conformance levels **\[Proposal\]**:

1. **Reader:** opens a package read-only, verifies manifest chain, reads records and files.
2. **Writer:** creates packages and runs that pass the validator.
3. **Journal:** reads, writes and merges journals, including release and visibility.

All test data MUST be synthetic.

**Versioning.** The spec and its schemas are released together as one set with one version (semantic versioning). Each release has its own folder `schemas/<major.minor>/`; a package states the set in `manifest.format_version` and is validated against exactly that folder. A schema that did not change is carried into the next folder unchanged, and its own `version` keyword shows in which release it last changed (e.g. `message` stays `0.1.0` while `event` becomes `0.2.0`); the changelog names the changed schemas. Because every record type builds on `common.schema.json`, a change there is a change for all types. A reader MUST refuse a major version it does not know and SHOULD read newer minor versions, ignoring unknown fields.

## 11. Relation to CASE/UCO and AFF4-L

ARCA complements both rather than replacing them.

| Format | Purpose | Relation to ARCA |
| --- | --- | --- |
| CASE/UCO | Semantic exchange of investigative information as linked data | ARCA stores and exchanges large cases efficiently; a defined ARCA-to-CASE mapping exports selected or released content. Exporting whole large cases is impractical: the CASE/UCO SDK cites roughly 32,000 objects per 16 GB RAM. |
| AFF4-L | Logical evidence container (ZIP64-based, RDF metadata) | Considered as internal container and not chosen: write libraries are immature, the format has no package-level integrity check, and RDF metadata is slow for millions of files. An ARCA-to-AFF4-L export is planned for hand-over to tools that read AFF4-L. |

Both mappings are planned as companion documents, not part of v0.1.
