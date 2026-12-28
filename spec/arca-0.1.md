# ARCA Specification v0.1

**Artifact Records and Case Archive**: an open format for exchanging the results of forensic tools.

Draft, 2026-12-28

## 1. What ARCA is

Forensic tools decode the same data, but each stores its results in its own format. ARCA is one common format in between: an *importer* reads the output of a tool into an ARCA package, an *exporter* writes a package into the format of another tool.

- The common items (messages, calls, contacts, locations, media and so on) have the same fields, whatever tool they came from.
- The original record of the tool is always kept next to them. Nothing is lost.
- Every record leads back to its origin: the tool that decoded it and the place where it was found.

ARCA stores the results of tools. It does not parse raw device data, decrypt, or define user interfaces, access control or annotations.

**Conventions.** MUST, SHOULD and MAY as in RFC 2119. Items tagged **\[Proposal\]** are not yet confirmed. Times are UTC unless stated. Hashes are lowercase hex.

**License.** Specification text and JSON Schemas under CC BY 4.0; reference code, examples and test vectors under Apache-2.0. Implementations of any license, including closed source, are welcome.

## 2. An example

A package is a folder with a manifest and ZIP files:

```
example.arca/
  manifest.json              # what was imported, with which tool, from which device
  containers/
    r-<run_id>-000.zip       # records.jsonl (one record per line), files/<sha256>, ...
```

One line of `records.jsonl`, here a chat message with two pictures, one of which the tool did not deliver:

```json
{
  "type": "message",
  "record_id": "3f7a4fb5ae98d2eb9a3fba3d85ab7e6c",
  "run_id": "0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e",
  "device_id": "dev-01",
  "times": [{"role": "sent", "raw": 1700000000, "encoding": "unix_seconds", "utc": "2023-11-14T22:13:20Z"}],
  "parties": [{"role": "from", "kind": "phone", "value": "+999 0000001", "display_name": "Synthetic Person"}],
  "text": "Synthetic test message",
  "attrs": {"direction": "incoming", "service": "whatsapp", "thread": {"id": "17", "label": "Test chat"}},
  "files": [
    {"role": "attachment", "sha256": "0cc48162eedd91e73a1a4b602f8a87cd9fd3b34f1f5e97d12cf61a59ae1c3ad6",
     "original_path": "data/media/0/Pictures/IMG_0001.jpg"},
    {"role": "attachment", "missing": "not_in_source", "name": "IMG_0002.jpg"}
  ],
  "sources": [{"path": "data/data/com.example.chat/databases/chat.db", "tables": ["message"], "row": "_id: 7"}],
  "locator": "table=messages;rowid=4711",
  "raw": {"rowid": 4711, "date": 1700000000, "text": "Synthetic test message"},
  "provenance": {
    "source_sha256": "d3e4acabea044e0021faae84bb174e33ea597afeec8da7fdbb11f67ef691067d",
    "locator": "table=messages;rowid=4711",
    "tool": "ExampleTool", "tool_version": "1.0",
    "plugin": "example-importer", "plugin_version": "0.1.0",
    "run_id": "0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e"
  }
}
```

| Field | In plain words |
| --- | --- |
| `type` | What the item is (section 4.2) |
| `times`, `parties`, `text` | When, who, what |
| `attrs` | Fields of this record type, e.g. the direction of a message |
| `files` | Files that **belong to** the record, e.g. attachments (section 4.3) |
| `sources` | Where the item was **in the evidence**, e.g. in which database of the phone (section 5.1) |
| `raw` | The complete record as the tool delivered it |
| `provenance` | Which input, tool and importer it came from (section 5.2) |
| `locator` | Technical field: position in the imported file (section 5.2) |

**The way back:** `sources` leads back to the evidence: here row `_id: 7` of table `message` in `chat.db` on the phone. It is there only if the tool names the place. `locator` is a technical field: the position in the imported file, from which the record ID is computed.

All fields with their allowed values, and a filled-in example for every record type, are in [`fields.md`](fields.md), generated from the JSON Schemas in `schemas/0.1/`.

## 3. Package

### 3.1 Layout

A package consists of `manifest.json` and the folder `containers/`. It MAY have a folder `ext/<vendor>/` for data of one application; readers MAY ignore it. A package MAY be transported as a single ZIP of the folder.

Names inside the package MUST be ASCII, MUST NOT depend on case sensitivity and MUST be valid on NTFS, ext4 and exFAT. Paths inside the package are relative and use `/`.

### 3.2 Manifest

`manifest.json` lists the *runs* of the package. A run is one import. Most packages have exactly one.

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
                   "evidence_ref": "<exhibit number>", "parent_device_id": null,
                   "acquisition": {"name": "phone_a.zip", "sha256": "...", "type": "full file system",
                                   "time": {"role": "acquired", "raw": "2026-12-18T09:30:00Z", "encoding": "iso8601",
                                            "utc": "2026-12-18T09:30:00Z"},
                                   "tool": {"name": "ExampleAcquire", "version": "3.1"}}}],
      "inputs": [{"name": "export.db", "size": 104857600, "sha256": "...", "md5": null, "sha1": null}],
      "containers": [{"name": "containers/r-0193f4b3-000.zip", "size": 3758096384, "sha256": "..."}],
      "counts": {"records": 1250000, "files": 84000, "rejected": 12},
      "prev_hash": null,
      "entry_hash": "<see section 9.1>"
    }
  ],
  "signatures": []
}
```

| Field | Meaning |
| --- | --- |
| `package_id`, `run_id` | UUIDv7 **\[Proposal\]** |
| `tool` | The tool whose output was imported |
| `plugin` | The program that read it, i.e. the importer |
| `host` | The application that wrote the package; it can be the importer itself |
| `inputs` | The imported files. SHA-256 is mandatory; MD5 and SHA-1 only when supplied, for comparison with tool reports |
| `devices` | The devices or data sources in the input |
| `containers` | The ZIP files of this run with their hashes |
| `origin`, `selection`, `prev_hash`, `entry_hash`, `signatures` | See section 9 |

**Devices.**

- `evidence_ref` (optional) is the exhibit number in the lab's own scheme. It leads back to the seized item.
- `acquisition` (optional) describes the acquisition the input was made from: name, hash (`sha256`, `md5` or `sha1`, whichever is stated), type, time and acquisition tool. All of these are optional. The values come from the input or are given by hand at import; what is not known stays empty.
- `parent_device_id` (optional) names the device this one belongs to, e.g. the phone of a SIM card. Whether SIM cards, memory cards or several extractions are devices of their own is the choice of the lab and the importer.
- Each `device_id` is listed once. A record names its device in `device_id`. With exactly one device it MAY be omitted, with several it is required, with none it MUST be absent. The same applies to lines of `files.jsonl`.
- An importer MUST NOT guess the device. For records the input does not assign, it lists an extra device, e.g. with the label `unassigned`, and says so in its log **\[Proposal\]**.

### 3.3 Containers

Each run writes one or more ordinary ZIP files (ZIP64, not split or spanned):

| Entry | Content |
| --- | --- |
| `run.json` | The run's manifest entry, without container hashes |
| `records.jsonl` | One record per line. MAY be split into `records-NNN.jsonl` |
| `files/<sha256>` | Content of a file, byte-identical to the source, named by its hash |
| `files.jsonl` | Name, original path and file system times of each file. One content can have several names |
| `rejected.jsonl` | Lines that could not be stored as a record, with the reason |
| `log.jsonl` | Log of the importer |

- A line that cannot be stored goes to `rejected.jsonl` and is counted in the manifest, never dropped silently.
- `files/` entries are stored uncompressed **\[Proposal\]**, so that a reader can jump inside a video. Text-like files MAY be deflated. All other entries are deflated.
- A file whose content is already in the package is not stored again.
- A ZIP file is written as `.partial`, then hashed, renamed and added to the manifest. After that it never changes.
- ZIP files SHOULD NOT exceed 3.5 GiB **\[Proposal\]**, so that they fit on FAT32 media. A larger single file gets its own.
- Readers MUST check that the local header name of a file equals `files/<sha256>`.

## 4. Records

### 4.1 Every record

- Every record has a `type`, a `locator`, `raw` and `provenance`. Little else is required, because sources differ widely.
- `raw` holds the complete original record, including every field that was not mapped.
- What the source does not state stays null or absent. A producer MUST NOT fill gaps with guesses or placeholders.
- A field that ARCA does not have is added as `x-<producer>.<field>`. Readers keep such fields without interpreting them.
- A producer MUST document how it maps the fields of a tool, because tools define "deleted", "read" or "direction" differently.

### 4.2 Record types

| Type | Required | Examples |
| --- | --- | --- |
| `message` | Direction (`unknown` allowed) | Chats, SMS, e-mail |
| `call` | | Phone and VoIP calls |
| `contact` | | Address books, app contacts |
| `location` | Latitude, longitude (WGS 84) | GPS, Wi-Fi, EXIF |
| `media` | One file with role `self`, its content in the package | Photos, videos, audio, documents |
| `web_visit` | Time, URL, scope | Browser history |
| `app_usage` | Time, app, activity | knowledgeC, Biome, Screen Time, usagestats |
| `log_entry` | Time, log format | EVTX, systemd journal, Apple unified log, logcat |
| `event` | Time, category | Screen lock, power, connectivity, notifications |
| `finding` | Category, short text | Keyword hits, crypto hits, rule matches |
| `other` | | Everything without a better type |

**Incomplete items keep their type.** A deleted message without text is still a `message`, a call with a withheld number still a `call`. The package stays valid; the validator reports a warning for:

| Type | Reported when |
| --- | --- |
| `message` | Neither a time nor a thread id; or neither text nor file, unless `kind` is `system`, `call_event`, `location` or `contact` |
| `call` | No time; no party |
| `contact` | Neither a name nor an identifier |
| `location` | No time |

**App.** `attrs.app` is the bundle or package id, `attrs.app_name` the display name, each only as the source or tool states it. A producer MUST NOT derive one from the other. A log or database from which an entry was read (e.g. knowledgeC) is not the app.

### 4.3 Files of a record

`files[]` lists all files that belong to the record, each with its `role` (e.g. `attachment`):

- **The content is in the package:** `sha256` names it. The content is in `files/<sha256>`.
- **The content is missing:** the tool names the file but did not deliver it, e.g. a picture that was not exported. The entry then has `missing` with the reason, and what the tool says about the file: `name`, `original_path`, `url`, `mime`, `size`, `sha256`. Without this entry the message would look as if it never had a picture.

| `missing` | Reason |
| --- | --- |
| `not_in_source` | The input names the file but does not contain it |
| `remote_only` | The input has only a URL. The URL is never fetched |
| `unreadable` | The content is in the input but cannot be read |
| `unknown` | The input does not say |

`original_path` is the place of the file itself in the evidence, if the tool states it. It MUST NOT be filled with the place of the record, e.g. the database of the message a picture is attached to.

### 4.4 Times

Every time keeps the original value next to the converted one:

```json
{"role": "sent", "raw": "694287600", "encoding": "apple_cocoa_seconds",
 "utc": "2023-01-01T17:40:00Z", "tz_assumed": "UTC", "precision": "s", "source_note": null}
```

- `role` says which moment it is, `raw` is the value as stored, `utc` the converted value.
- `encoding` comes from the list in `schemas/0.1/timestamp-encodings.json` **\[Proposal\]**. With an unknown encoding `utc` stays empty.
- `utc` is computed from `raw` and `encoding` by the application that writes the package **\[Proposal\]**.
- `tz_assumed` is the time zone applied to a local time. If the zone is not known and none is applied, it MUST be the word `unknown`, and `utc` stays empty. A reader MUST NOT treat such a time as UTC. Null or absent means that no zone had to be assumed.

## 5. Where a record comes from

The chain leads from the exhibit to the record:

```
exhibit  -->  acquisition  -->  output of the tool  -->  ARCA
```

**For the whole input**, the run in the manifest holds the chain:

| Step | Field | Known from |
| --- | --- | --- |
| Exhibit | `devices[].evidence_ref` | The input, or given by hand at import |
| Acquisition | `devices[].acquisition` | The input, or given by hand at import |
| Output of the tool | `inputs` with its hash, `tool` | Always there; `tool` is null if the input names none |
| ARCA | `plugin`, `host` and the times of the run | Always there |

**For a single record**, `sources` names the exact place in the acquisition, but only if the tool states it.

**Example:** a CSV file with messages often says nothing about where they come from. Exhibit and acquisition are then given by hand at import, so the chain is complete for the file. For the single message it ends at the line of the CSV file, and `sources` is absent.

### 5.1 In the evidence: `sources`

The optional list `sources[]` says where the item was in the evidence, e.g. in which file of the extraction. It shows, for example, that one of two equal messages comes from the live database and the other from a backup.

| Field | Meaning | Example |
| --- | --- | --- |
| `path` | Path of the source file | `data/data/com.example.chat/databases/chat.db` |
| `tables` | Database tables named for this file | `["message", "chat"]` |
| `row` | Row with the name of its key | `_id: 7` |
| `offset` | Offset | `40960` |
| `position` | Position exactly as the tool states it, if the other fields do not hold all of it | `/map/string[@name='owner']` |

- A producer fills only what the tool states. It MUST NOT derive a value or look it up in the evidence. An entry has at least one field; if the tool states nothing, the list is absent.
- Several entries are all places the tool names. They do not say which place delivered which field.
- An `offset` is the tool's statement. It does not mean that the record starts there.

**Duplicates.** The same item from two sources stays two records. Grouping them is left to the reader.

### 5.2 In the tool's output: `provenance` and `locator`

| Field | Meaning | Example |
| --- | --- | --- |
| `source_sha256` | Hash of the imported file the record was read from | `9f86d0...` |
| `locator` | Position in that file. The importer defines the form | `table=messages;rowid=4711`, `xpath=/report/...[12]` |
| `tool`, `tool_version` | Tool that produced this file, as it reports itself | |
| `plugin`, `plugin_version` | Importer that read it | `example-importer 0.1.0` |
| `run_id` | Run the record belongs to | |

Every record MUST carry these fields. If the imported file was itself made from another one (e.g. by decryption), its own provenance leads on to that one, back to the original input.

**Record ID.** `record_id` = first 32 hex characters of SHA-256 over `source_sha256 \x00 locator \x00 type` **\[Proposal\]**. Importing the same file again gives the same IDs. An importer that changes the form of its locators MUST bump its major version (the minor version while the major version is 0) and SHOULD ship a mapping from old to new locators.

## 6. Messages

One record per message, also with several attachments. Chats, SMS and e-mail use the same type.

| Field | Values | Meaning |
| --- | --- | --- |
| `times[].role` | `message`, `sent`, `received`, `read`, `delivered`, `played`, `edited`, `deleted`, `expires`, or `x-...` | Which moment the time describes. `message` = the tool shows a time without saying which moment it is; a producer MUST NOT turn it into `sent` or `received` by guessing |
| `parties[].role` | `from`, `to`, `cc`, `bcc`, `mentioned`, or `x-...` | Role in this message |
| `parties[].kind` | `phone`, `email`, `user_id`, `handle`, `name`, `other` | What the value is |
| `parties[].is_self` | true, false, null | Belongs to the device or account owner; null = unknown |
| `text` | string or null | Message body as delivered by the tool |
| `files[].role` | `attachment`, `thumbnail`, `voice_note`, `sticker`, `avatar` | Role of the file |
| `attrs.direction` | `incoming`, `outgoing`, `unknown` | From the device owner's point of view. Required |
| `attrs.service` | lowercase name, e.g. `sms`, `imessage`, `whatsapp`, `signal`, `email` | Transport or service |
| `attrs.app`, `attrs.app_name` | id, display name | App that stored the message (section 4.2) |
| `attrs.kind` | `text`, `media`, `location`, `contact`, `call_event`, `system`, `other` | Nature of the message |
| `attrs.thread` | `{id, label, is_group}` | Conversation; `id` is unique within the source |
| `attrs.source_message_id` | string | The app's own message id |
| `attrs.reply_to` | string | `source_message_id` of the message replied to |
| `attrs.status` | `draft`, `pending`, `sent`, `delivered`, `read`, `failed`, `unknown` | Delivery state as stored |
| `attrs.deleted`, `attrs.deleted_how` | bool; string such as `recoverable`, `carved`, `wal` | Deletion state and how the tool found it |
| `attrs.edited`, `attrs.forwarded` | bool | Flags as stored |
| `attrs.subject` | string | E-mail subject |
| `attrs.source_artifact` | string | Name of the tool's artifact |

If a producer infers `direction`, `is_self` or `deleted`, it MUST say so in its mapping documentation.

## 7. Web visits, app usage, log entries, events

These four types have at least one time. `event` takes only what fits no more specific type. The value lists of `scope`, `activity`, `log_format`, `level` and `category` are **\[Proposal\]**; see [`fields.md`](fields.md).

- **All four:** The time role `recorded` means when the source wrote the entry, not when the activity happened. `attrs.synced` and `attrs.source_device` mark entries that came from another device according to the source; a reader MUST NOT attribute them to the examined device without checking.
- **`web_visit`:** `attrs.scope` = `visit` is one single visit. `url` is one history entry per URL with counters and the time role `last_visited`; it is not a visit. `attrs.transition` stays as stored.
- **`app_usage`:** `attrs.activity` is `in_focus` (an interval, requires a `start` time), `launch`, `foreground`, `background`, `stop`, `visible` (single changes), `summary` (usage over `attrs.period`, requires `duration_s` or `launch_count`) or `other`. `activity_as_stored` keeps the source value.
- **`log_entry`:** `text` is the message as stored or rendered. `attrs.description` is an interpretation added by the tool. `attrs.level` is normalized; the producer MUST document how and keep `level_as_stored`.
- **`event`:** `attrs.category` comes from a fixed list or is `x-<producer>.<name>`. `subject`, `state_as_stored` and `value` say what happened, as stored.

Examples of how fields of the LEAPPs, EvtxECmd and journald map to these types and to `message` are in [`examples/mappings.md`](../examples/mappings.md).

## 8. Importers and exporters are independent

If a tool changes its format, only the importer and exporter of that tool change. All others keep working. This holds only if they meet in the common fields and nowhere else.

**Importers**

- An importer MUST use the common field if one fits. `x-<producer>.<field>` is for what has no common field, or for keeping the stored value next to the normalized one.
- If a tool delivers the same information in a new form (e.g. a database instead of an XML report), the importer SHOULD fill the same common fields as before.

**Exporters**

- An exporter MUST work from the common fields. It MUST NOT need or interpret `x-` fields or `raw`. It MAY pass them on as they are.
- It MAY show a time with an `x-` role together with that role. If a time with a common role exists, that one MUST be the main time.
- **Exception, same tool:** for records that came from the format it writes (e.g. UFDR to ARCA to UFDR), an exporter MAY use `x-` fields and `raw` to restore more. It MUST check the content of each such record first, because `plugin` and `tool` are only a hint, MUST fall back to the common fields, and MUST document what it restores this way.
- If an exporter needs something that is only in an `x-` field of another tool, the common model has a gap. It is closed in the specification, not in the exporter.

## 9. Integrity, partial imports, export receipts

A first reader can skip this section. A writer needs 9.1, and 9.2 if it filters.

### 9.1 Hashes

- `entry_hash` is the SHA-256 over the run's manifest entry without `entry_hash`, as canonical JSON (RFC 8785) **\[Proposal\]**. `prev_hash` is the `entry_hash` of the run before, null for the first. A changed or removed run is thus detectable.
- Readers MUST verify these hashes and SHOULD verify the hashes of the containers. A full verification also checks the hash of every stored file.
- `signatures` is reserved for detached signatures over the latest `entry_hash` **\[Proposal\]**.

### 9.2 Partial imports

If a run took only a part of the input, e.g. only messages or only one app, `selection` MUST say so: `types`, `apps`, `artifacts`, the names they were compared with, and how many records were left out. A reader MUST show that such a run is incomplete. Absent or null means that everything the importer supports was taken.

- Apps are matched by whole names. Records that name no app are left out and counted, never guessed.
- Record IDs are the same with and without a selection. A full import of the same input therefore goes into a new package.

### 9.3 Packages made from another package

`origin` names the source package (`package_id` and its latest `entry_hash`), e.g. for a selection from it. Run IDs, record IDs and file hashes stay the same. Otherwise `origin` is null.

### 9.4 Export receipts

An exporter SHOULD write a receipt next to its output, so that exported data can be traced back to the seized item: `arca-export-receipt.json` (`export-receipt.schema.json`) and the exported record IDs, sorted, one per line, in `arca-export-records.txt`. The receipt says what was exported, from which runs, devices, exhibits and inputs, by whom, when, with which program and into which format, and it lists the hash of every output file and of the record list. Lab-specific fields, e.g. a case number, go into `x-<producer>.<field>`.

## 10. Conformance and versions

- **Reader:** opens a package read-only, verifies the hashes of section 9.1, and reads records and files **\[Proposal\]**.
- **Writer:** creates packages that pass the validator **\[Proposal\]**.

The repository contains the JSON Schemas, a reference validator (`tools/arca_validate/`), and small valid and deliberately broken test packages (`tests/vectors/`). Validating every record while writing is OPTIONAL; a package can be checked with the validator at any time. All test data MUST be synthetic.

The specification and its schemas are released together under one version. `format_version` in the manifest names the folder `schemas/<major.minor>/` a package is validated against. The `version` in each schema shows in which release that schema last changed. A reader MUST refuse a major version it does not know and SHOULD read newer minor versions, ignoring unknown fields.

ARCA complements CASE/UCO (exchange as linked data) and AFF4-L (container for logical evidence). Mappings to both are planned as separate documents.

## 11. Open question: storage format

How should the records be stored inside a package? Version 0.1 as written here uses option A. The question is open until the first release. The fields are the same in both options, and pictures, videos and other files stay in the ZIP either way.

**Option A: JSON lines in the ZIP (as specified today).** One line of text per record.

- Can be read with any programming language, if need be with a text editor.
- An importer only writes text, one line per record.
- Errors are found by the validator, or while writing if the importer checks each line against the schema. To search or filter, a reader has to load the records first.

**Option B: records in an SQLite database next to the ZIP.** Predefined tables, several rows per record.

- Can be searched and filtered with SQL directly in the package.
- The database itself rejects missing required fields, unknown values and duplicate IDs. References between tables are checked only if the importer switches this on, and a file missing in the ZIP is not noticed, so a validator is still needed.
- Needs SQLite to read and write, and takes more space than compressed text.
