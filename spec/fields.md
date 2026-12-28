# ARCA field reference

Generated from the JSON Schemas in `schemas/0.1/` and the examples in `examples/records/` by `tools/gen_field_docs.py`. Do not edit by hand; change the schema and regenerate. This file has no version of its own: every section states the version of the schema it was generated from.

**How to read the tables.** *Required* = yes: the field MUST be present whenever its parent object is present. *Required* = yes with "at least N" in *Values*: the array MUST be present and hold at least N items. *Null* = yes: the value MAY be `null`; this does not make the field optional. `x-…` values and `x-<producer>.<field>` fields are producer extensions. *Additional rules* list requirements that depend on several fields.

## Record types

Each type starts with a filled-in example (synthetic data, from `examples/records/`). Fields the source does not state are left out.

Every record also carries the fields the host adds when it commits a run, see [Host fields](#host-fields). The examples do not show them.

### `message`

A single message in any messaging service or e-mail, as delivered by a plugin in records.jsonl.

**Example.** An incoming chat message with a picture.

```json
{
  "type": "message",
  "times": [
    {"role": "sent", "raw": 1700000000, "encoding": "unix_seconds", "utc": "2023-11-14T22:13:20Z"},
    {"role": "read", "raw": 1700000060, "encoding": "unix_seconds", "utc": "2023-11-14T22:14:20Z"}
  ],
  "parties": [
    {"role": "from", "kind": "phone", "value": "+999 0000001", "value_norm": "+9990000001", "display_name": "Synthetic Person", "is_self": false},
    {"role": "to", "kind": "phone", "value": "+999 0000002", "value_norm": "+9990000002", "is_self": true}
  ],
  "text": "Here is the picture",
  "files": [
    {"role": "attachment", "sha256": "0cc48162eedd91e73a1a4b602f8a87cd9fd3b34f1f5e97d12cf61a59ae1c3ad6",
     "original_path": "data/media/0/Pictures/IMG_0001.jpg"}
  ],
  "attrs": {
    "direction": "incoming", "kind": "media", "status": "read",
    "service": "examplechat", "app": "com.example.chat", "app_name": "Example Chat",
    "thread": {"id": "17", "label": "Synthetic Person", "is_group": false},
    "source_message_id": "MSG-0007"
  },
  "sources": [{"path": "data/data/com.example.chat/databases/chat.db", "tables": ["message"], "row": "_id: 7"}],
  "locator": "table=messages;rowid=4711",
  "raw": {"rowid": 4711, "sender": "+999 0000001", "sent": 1700000000, "read": 1700000060, "body": "Here is the picture"}
}
```

Version **0.1.0** · Schema: `schemas/0.1/message.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"message"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp) | When the message was e.g. sent, received and read |
| `times[].role` | yes |  | `message`, `sent`, `received`, `read`, `delivered`, `played`, `edited`, `deleted`, `expires`, `x-…` | Which moment the time describes, e.g. read = when the message was read. message = the tool shows a time without saying which moment it is |
| `parties` | yes |  | array of [Party](#party) | Sender, recipients and persons mentioned |
| `parties[].role` | yes |  | `from`, `to`, `cc`, `bcc`, `mentioned`, `x-…` | Role in this message, e.g. from = sender, to = recipient |
| `text` | no | yes | string | The message body as delivered by the tool |
| `files` | yes |  | array of [File reference](#file-reference) | Files sent with the message, e.g. a picture or voice note |
| `files[].role` | yes |  | `attachment`, `thumbnail`, `voice_note`, `sticker`, `avatar` | What the file is for the message, e.g. attachment = a picture sent with it |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.direction` | yes |  | `incoming`, `outgoing`, `unknown` | From the device owner's point of view, e.g. incoming = received by the owner |
| `attrs.service` | no | yes | string | Lowercase service name, e.g. sms, mms, rcs, imessage, whatsapp, signal, telegram, email |
| `attrs.app` | no | yes | string | Bundle or package id of the app, if known |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.kind` | no | yes | `text`, `media`, `location`, `contact`, `call_event`, `system`, `other` | Nature of the message, e.g. text, or system for a notice such as "X joined the group" |
| `attrs.thread` | no | yes | object | The conversation the message belongs to, e.g. a chat or group |
| `attrs.thread.id` | no | yes | string | Id of the conversation, unique within the source, e.g. 17 |
| `attrs.thread.label` | no | yes | string | Name of the conversation as shown, e.g. Test chat |
| `attrs.thread.is_group` | no | yes | boolean | true for a group, false for a conversation of two, null if not known |
| `attrs.source_message_id` | no | yes | string | The app's own id, e.g. a GUID |
| `attrs.reply_to` | no | yes | string | source_message_id of the message replied to |
| `attrs.status` | no | yes | `draft`, `pending`, `sent`, `delivered`, `read`, `failed`, `unknown` | Delivery state as stored, e.g. delivered |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the message as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.edited` | no | yes | boolean | true if the source marks the message as edited, null if it does not say |
| `attrs.forwarded` | no | yes | boolean | true if the source marks the message as forwarded, null if it does not say |
| `attrs.subject` | no | yes | string | Subject line, e.g. of an e-mail |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `call`

A phone or VoIP call, as delivered by a plugin in records.jsonl.

**Example.** A missed call; the caller left a voicemail, and the tool delivered its transcription.

```json
{
  "type": "call",
  "times": [
    {"role": "start", "raw": 1700000300, "encoding": "unix_seconds", "utc": "2023-11-14T22:18:20Z"}
  ],
  "parties": [
    {"role": "from", "kind": "phone", "value": "+999 0000001", "value_norm": "+9990000001", "display_name": "Synthetic Person", "is_self": false},
    {"role": "to", "kind": "phone", "value": "+999 0000002", "value_norm": "+9990000002", "is_self": true}
  ],
  "text": "Hello, this is a synthetic voicemail. Please call me back.",
  "files": [
    {"role": "voicemail", "sha256": "a38ac78ac9cee3a42c9e44e435c491bd2df9443b4a64b75b4e42dcc4c3c890ff",
     "original_path": "data/data/com.example.phone/files/voicemail_12.amr"}
  ],
  "attrs": {
    "direction": "incoming", "status": "missed", "media": "audio", "duration_s": 0, "is_group": false,
    "service": "phone", "source_call_id": "12"
  },
  "sources": [{"path": "data/data/com.example.phone/databases/calls.db", "tables": ["calls"], "row": "_id: 12"}],
  "locator": "table=calls;rowid=12",
  "raw": {"rowid": 12, "number": "+999 0000001", "date": 1700000300, "duration": 0, "kind": "missed",
          "transcription": "Hello, this is a synthetic voicemail. Please call me back."}
}
```

Version **0.1.0** · Schema: `schemas/0.1/call.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"call"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp) | When the call started, was answered and ended |
| `times[].role` | yes |  | `start`, `connected`, `end`, `x-…` | Which moment the time describes, e.g. connected = the call was answered |
| `parties` | yes |  | array of [Party](#party) | Caller, called party and other participants |
| `parties[].role` | yes |  | `from`, `to`, `participant`, `x-…` | Role in this call, e.g. from = caller, to = called party |
| `text` | no | yes | string | Text for the call, e.g. the transcription of a voicemail. Empty for most calls |
| `files` | yes |  | array of [File reference](#file-reference) | Files of the call, e.g. a voicemail or a recording |
| `files[].role` | yes |  | `recording`, `voicemail`, `avatar`, `x-…` | What the file is for the call, e.g. recording |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.direction` | no | yes | `incoming`, `outgoing`, `unknown` | From the device owner's point of view |
| `attrs.duration_s` | no | yes | number, ≥ 0 | Duration in seconds as stated by the source |
| `attrs.service` | no | yes | string | Lowercase service name, e.g. phone, facetime, whatsapp, signal |
| `attrs.app` | no | yes | string | Bundle or package id of the app, if known |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.status` | no | yes | `answered`, `missed`, `rejected`, `blocked`, `cancelled`, `failed`, `unknown` | How the call ended up, e.g. missed |
| `attrs.media` | no | yes | `audio`, `video`, `unknown` | Audio or video call, e.g. audio |
| `attrs.is_group` | no | yes | boolean | true for a call with several participants, false if not, null if not known |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the call as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_call_id` | no | yes | string | The app's own id for the call |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `contact`

An entry in an address book or an app's contact list, as delivered by a plugin in records.jsonl.

**Example.** An address book entry with a phone number, an e-mail address and a picture.

```json
{
  "type": "contact",
  "times": [
    {"role": "created", "raw": 1690000000, "encoding": "unix_seconds", "utc": "2023-07-22T04:26:40Z"}
  ],
  "parties": [
    {"role": "contact", "kind": "phone", "value": "+999 0000001", "value_norm": "+9990000001"},
    {"role": "contact", "kind": "email", "value": "person@example.invalid"}
  ],
  "files": [
    {"role": "avatar", "sha256": "faea6920e19ee3d717bea4b3b927a552aae5421362e8bc7db24612d9850a32b8"}
  ],
  "attrs": {
    "name": "Synthetic Person", "given_name": "Synthetic", "family_name": "Person",
    "organization": "Example Org", "notes": "Met at the example fair",
    "account": "owner@example.invalid", "source_contact_id": "3"
  },
  "sources": [{"path": "data/data/com.example.contacts/databases/contacts.db", "tables": ["contacts", "data"], "row": "_id: 3"}],
  "locator": "table=contacts;rowid=3",
  "raw": {"rowid": 3, "name": "Synthetic Person", "phone": "+999 0000001", "email": "person@example.invalid",
          "company": "Example Org", "note": "Met at the example fair", "created": 1690000000}
}
```

Version **0.1.0** · Schema: `schemas/0.1/contact.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"contact"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp) | When the entry was e.g. created or changed |
| `times[].role` | yes |  | `created`, `modified`, `last_contacted`, `x-…` | Which moment the time describes, e.g. created = the contact was saved |
| `parties` | yes |  | array of [Party](#party) | The contact's phone numbers, e-mail addresses and other identifiers, one entry each |
| `parties[].role` | yes |  | `contact`, `owner`, `x-…` | contact = identifier of the contact; owner = owner of the address book |
| `text` | no | yes | string | Usually empty; the name is in attrs.name, notes are in attrs.notes |
| `files` | yes |  | array of [File reference](#file-reference) | Files of the contact, e.g. the contact's picture |
| `files[].role` | yes |  | `avatar`, `attachment`, `x-…` | What the file is for the contact, e.g. avatar = the contact's picture |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.name` | no | yes | string | Display name as stored |
| `attrs.given_name` | no | yes | string | First name as stored, e.g. Synthetic |
| `attrs.family_name` | no | yes | string | Last name as stored, e.g. Person |
| `attrs.organization` | no | yes | string | Company or organization as stored, e.g. Example Org |
| `attrs.notes` | no | yes | string | Notes on the contact as stored, e.g. met at the test lab |
| `attrs.app` | no | yes | string | Bundle or package id of the app that stored the contact |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.account` | no | yes | string | Account the contact belongs to, as stored |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the contact as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_contact_id` | no | yes | string | The app's own id for the contact |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `location`

A position, normally at a point in time, as delivered by a plugin in records.jsonl.

**Example.** A GPS position stored by a map app.

```json
{
  "type": "location",
  "times": [
    {"role": "recorded", "raw": 1700000400, "encoding": "unix_seconds", "utc": "2023-11-14T22:20:00Z"}
  ],
  "parties": [],
  "files": [],
  "attrs": {
    "latitude": 0.5, "longitude": -0.25, "accuracy_m": 12, "altitude_m": 35.5,
    "speed_mps": 1.4, "heading_deg": 90, "fix_source": "gps", "label": "Synthetic place",
    "app": "com.example.maps", "app_name": "Example Maps"
  },
  "sources": [{"path": "data/data/com.example.maps/databases/track.db", "tables": ["points"], "row": "id: 88"}],
  "locator": "table=locations;rowid=88",
  "raw": {"rowid": 88, "time": 1700000400, "lat": 0.5, "lon": -0.25, "acc": 12, "alt": 35.5, "speed": 1.4, "bearing": 90,
          "provider": "gps", "name": "Synthetic place"}
}
```

Version **0.1.0** · Schema: `schemas/0.1/location.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"location"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp) | When the position was recorded, or start and end of a stay |
| `times[].role` | yes |  | `recorded`, `start`, `end`, `x-…` | Which moment the time describes, e.g. recorded = the position was stored; start and end = a stay |
| `parties` | yes |  | array of [Party](#party) | The person the position belongs to, if the source names one. Usually empty |
| `parties[].role` | yes |  | `owner`, `x-…` | Role for this position, e.g. owner = the person the position belongs to |
| `text` | no | yes | string | Usually empty; a place name or address is in attrs.label |
| `files` | yes |  | array of [File reference](#file-reference) | Files of the position, e.g. the photo it was read from. Usually empty |
| `files[].role` | yes |  | `source`, `thumbnail`, `x-…` | What the file is for the position, e.g. source = the photo it was read from |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.latitude` | yes |  | number, -90 to 90 | WGS 84, decimal degrees |
| `attrs.longitude` | yes |  | number, -180 to 180 | WGS 84, decimal degrees |
| `attrs.accuracy_m` | no | yes | number, ≥ 0 | Horizontal accuracy in metres as stated by the source |
| `attrs.altitude_m` | no | yes | number | Altitude in metres as stated by the source, e.g. 112.5 |
| `attrs.speed_mps` | no | yes | number | Speed in metres per second as stated by the source, e.g. 1.4 |
| `attrs.heading_deg` | no | yes | number | Direction of movement in degrees as stated by the source, e.g. 90 |
| `attrs.fix_source` | no | yes | `gps`, `gnss`, `wifi`, `cell`, `ip`, `exif`, `manual`, `other`, `unknown` | Source of the fix |
| `attrs.label` | no | yes | string | Place name or address as stored |
| `attrs.app` | no | yes | string | Bundle or package id of the app that stored the location |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the position as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `media`

A photo, video, audio file or document, as delivered by a plugin in records.jsonl.

**Example.** A photo with its camera data. The time zone of the EXIF time is not known, so `utc` stays empty.

```json
{
  "type": "media",
  "times": [
    {"role": "captured", "raw": "2023-11-14 23:21:40", "encoding": "text", "utc": null, "tz_assumed": "unknown", "precision": "s",
     "source_note": "EXIF time without time zone"}
  ],
  "parties": [],
  "files": [
    {"role": "self", "sha256": "0cc48162eedd91e73a1a4b602f8a87cd9fd3b34f1f5e97d12cf61a59ae1c3ad6",
     "original_path": "data/media/0/Pictures/IMG_0001.jpg"},
    {"role": "thumbnail", "sha256": "a88772c4e2c097814ccd904d7fd520034cea9d7daa6a9651d8d0646b2dd06d3e"}
  ],
  "attrs": {
    "media_kind": "image", "mime": "image/jpeg", "width": 4032, "height": 3024,
    "camera_make": "ExampleCam", "camera_model": "EC-100", "latitude": 0.5, "longitude": -0.25,
    "album": "Pictures"
  },
  "sources": [{"path": "data/media/0/Pictures/IMG_0001.jpg"}],
  "locator": "table=photos;rowid=21",
  "raw": {"rowid": 21, "file": "IMG_0001.jpg", "taken": "2023-11-14 23:21:40", "size": "4032x3024", "camera": "ExampleCam EC-100",
          "lat": 0.5, "lon": -0.25}
}
```

Version **0.1.0** · Schema: `schemas/0.1/media.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"media"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp) | When the photo was taken, etc.: times stated inside the media or by the tool; file system times belong in files.jsonl |
| `times[].role` | yes |  | `captured`, `created`, `modified`, `added`, `x-…` | Which moment the time describes, e.g. captured = the photo was taken |
| `parties` | yes |  | array of [Party](#party) | Owner, author or persons shown, if the source names them. Usually empty |
| `parties[].role` | yes |  | `owner`, `author`, `depicted`, `x-…` | Role for this media, e.g. author = the person who made it, depicted = the person shown |
| `text` | no | yes | string | Text stored with the media, e.g. a caption. Usually empty |
| `files` | yes |  | array of [File reference](#file-reference), at least 1 | The media file itself and e.g. its thumbnail. Exactly one file has the role self; its content is in the package |
| `files[].role` | yes |  | `self`, `thumbnail`, `preview`, `sidecar`, `x-…` | What the file is for the record, e.g. self = the photo itself, thumbnail = its small preview |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.media_kind` | no | yes | `image`, `video`, `audio`, `document`, `other` | Kind of media, e.g. image |
| `attrs.mime` | no | yes | string | MIME type as stated by the source, e.g. image/jpeg |
| `attrs.width` | no | yes | integer, ≥ 0 | Width in pixels, e.g. 4032 |
| `attrs.height` | no | yes | integer, ≥ 0 | Height in pixels, e.g. 3024 |
| `attrs.duration_s` | no | yes | number, ≥ 0 | Length of a video or audio in seconds, e.g. 12.5 |
| `attrs.camera_make` | no | yes | string | Manufacturer of the camera as stored, e.g. from EXIF: ExampleCam |
| `attrs.camera_model` | no | yes | string | Model of the camera as stored, e.g. from EXIF: EC-100 |
| `attrs.latitude` | no | yes | number, -90 to 90 | WGS 84, decimal degrees, e.g. from EXIF |
| `attrs.longitude` | no | yes | number, -180 to 180 | WGS 84, decimal degrees, e.g. from EXIF |
| `attrs.app` | no | yes | string | Bundle or package id of the app that stored the media |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.album` | no | yes | string | Album or folder name in the gallery as stored, e.g. Screenshots |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the media as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `web_visit`

A visit to a URL in a browser or web view, or the per-URL history entry of a browser (scope), as delivered by a plugin in records.jsonl. Web searches and downloads are not web_visit; use event until they get their own types.

**Example.** A single visit to a page, opened through a link.

```json
{
  "type": "web_visit",
  "times": [
    {"role": "visited", "raw": 13344474200000000, "encoding": "webkit_microseconds", "utc": "2023-11-14T22:23:20Z"}
  ],
  "parties": [],
  "files": [],
  "attrs": {
    "scope": "visit", "url": "https://example.invalid/page", "title": "Example page",
    "browser": "ExampleBrowser", "profile": "Default", "transition": "link", "duration_s": 42,
    "source_visit_id": "301", "from_visit_id": "300", "from_url": "https://example.invalid/"
  },
  "sources": [{"path": "data/data/com.example.browser/History", "tables": ["visits", "urls"], "row": "id: 301"}],
  "locator": "table=visits;rowid=301",
  "raw": {"rowid": 301, "visit_time": 13344474200000000, "url": "https://example.invalid/page", "title": "Example page",
          "visit_duration": 42, "transition": "link", "from_visit": 300}
}
```

Version **0.1.0** · Schema: `schemas/0.1/web_visit.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"web_visit"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | When the page was visited. The role recorded means when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened |
| `times[].role` | yes |  | `visited`, `last_visited`, `first_visited`, `recorded`, `x-…` | Which moment the time describes, e.g. visited = the page was opened |
| `parties` | yes |  | array of [Party](#party) | The person or account that browsed, if the source names one. Usually empty |
| `parties[].role` | yes |  | `user`, `x-…` | Role for this visit, e.g. user = the person or account that browsed |
| `text` | no | yes | string | Usually empty; the page title is in attrs.title |
| `files` | yes |  | array of [File reference](#file-reference) | Files of the visit, e.g. the icon of the website. Usually empty |
| `files[].role` | yes |  | `favicon`, `thumbnail`, `snapshot`, `x-…` | What the file is for the visit, e.g. favicon = the icon of the website |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.url` | yes |  | string, non-empty | Address of the page as stored, e.g. https://example.invalid/page |
| `attrs.scope` | yes |  | `visit`, `url` | visit = one row per single visit (e.g. Chromium visits, Firefox moz_historyvisits, Safari history_visits); url = one row per URL with counters and last visit (e.g. Chromium urls, Firefox moz_places) |
| `attrs.title` | no | yes | string | Title of the page as stored, e.g. Example page |
| `attrs.browser` | no | yes | string | Browser or app as stored or as named by the tool, e.g. Chrome, Safari, Firefox |
| `attrs.profile` | no | yes | string | Browser profile as stored |
| `attrs.visit_count` | no | yes | integer, ≥ 0 | Number of visits to this URL as stored, e.g. 5 |
| `attrs.typed_count` | no | yes | integer, ≥ 0 | How often the URL was typed in, as stored, e.g. 2 |
| `attrs.typed` | no | yes | boolean | The source states that the URL was typed |
| `attrs.hidden` | no | yes | boolean | Hidden flag as stored |
| `attrs.transition` | no | yes | string | Transition or visit type exactly as stored or as shown by the tool; not normalized |
| `attrs.duration_s` | no | yes | number, ≥ 0 | Visit duration in seconds, if the source stores one |
| `attrs.source_visit_id` | no | yes | string | The source's own visit or URL id |
| `attrs.from_visit_id` | no | yes | string | The source's id of the referring visit |
| `attrs.from_url` | no | yes | string | URL of the referring visit, if resolved by the tool |
| `attrs.redirect_to_visit_id` | no | yes | string | The source's id of the visit this one redirected to |
| `attrs.synced` | no | yes | boolean | true if the source marks the entry as synced from another device (e.g. Safari history origin, knowledgeC/Biome sync); null = not stated |
| `attrs.source_device` | no | yes | string | Identifier of the device the entry originated on, as stored, if the source names one |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the entry as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `app_usage`

Use of an app on a device: launch, focus, foreground/background change or a usage summary, as delivered by a plugin in records.jsonl.

**Example.** One minute in which an app was used.

```json
{
  "type": "app_usage",
  "times": [
    {"role": "start", "raw": 721693500, "encoding": "apple_cocoa_seconds", "utc": "2023-11-14T22:25:00Z"},
    {"role": "end", "raw": 721693560, "encoding": "apple_cocoa_seconds", "utc": "2023-11-14T22:26:00Z"}
  ],
  "parties": [],
  "files": [],
  "attrs": {
    "app": "com.example.chat", "app_name": "Example Chat", "activity": "in_focus", "activity_as_stored": "/app/inFocus",
    "duration_s": 60, "synced": false
  },
  "sources": [{"path": "private/var/example/usage.db", "tables": ["usage"], "row": "id: 55"}],
  "locator": "table=app_in_focus;rowid=55",
  "raw": {"rowid": 55, "stream": "/app/inFocus", "bundle": "com.example.chat", "start": 721693500, "end": 721693560}
}
```

Version **0.1.0** · Schema: `schemas/0.1/app_usage.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"app_usage"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | When the app was used, e.g. start and end. The role recorded means when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened |
| `times[].role` | yes |  | `start`, `end`, `occurred`, `last_used`, `recorded`, `x-…` | Which moment the time describes, e.g. start = the app came to the foreground |
| `parties` | yes |  | array of [Party](#party) | The person or account that used the app, if the source names one. Usually empty |
| `parties[].role` | yes |  | `user`, `x-…` | Role for this usage, e.g. user = the person or account that used the app |
| `text` | no | yes | string | Usually empty; what happened is in attrs.activity |
| `files` | yes |  | array of [File reference](#file-reference) | Files of the usage, e.g. a screenshot. Usually empty |
| `files[].role` | yes |  | `icon`, `screenshot`, `x-…` | What the file is for the usage, e.g. icon = the icon of the app |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.app` | yes |  | string, non-empty | Bundle id, package name or executable as stored |
| `attrs.app_name` | no | yes | string | Display name, if the source has one |
| `attrs.app_version` | no | yes | string | Version of the app as stored, e.g. 2.1.0 |
| `attrs.activity` | yes |  | `in_focus`, `launch`, `foreground`, `background`, `stop`, `visible`, `summary`, `other` | in_focus = interval in which the app was used (start/end); launch, foreground, background, stop, visible = a single state change; summary = usage aggregated over a period (e.g. Screen Time, Android usagestats daily) |
| `attrs.activity_as_stored` | no | yes | string | Event or state value exactly as stored, e.g. MOVE_TO_FOREGROUND |
| `attrs.duration_s` | no | yes | number, ≥ 0 | Usage time in seconds as stated by the source |
| `attrs.launch_count` | no | yes | integer, ≥ 0 | How often the app was started, as stored, e.g. 3 |
| `attrs.launch_reason` | no | yes | string | Why the app was started, exactly as stored by the source, e.g. from a notification |
| `attrs.component` | no | yes | string | Activity or class name inside the app, e.g. Android component |
| `attrs.period` | no | yes | `day`, `week`, `month`, `year`, `other` | Aggregation period of a summary |
| `attrs.user` | no | yes | string | Device user, Android user id or account as stored |
| `attrs.synced` | no | yes | boolean | true if the source marks the entry as synced from another device (e.g. Safari history origin, knowledgeC/Biome sync); null = not stated |
| `attrs.source_device` | no | yes | string | Identifier of the device the entry originated on, as stored, if the source names one |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the entry as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

Additional rules:

- If `attrs.activity` = `"in_focus"`: `times` contains an item where `role` = `"start"`.
- If `attrs.activity` = `"summary"`: (`attrs.duration_s` present or `attrs.launch_count` present).

### `log_entry`

One entry of a system or application log (e.g. Windows event log, systemd journal, Apple unified log, syslog, logcat), as delivered by a plugin in records.jsonl. text holds the message as stored or rendered by the tool.

**Example.** An entry of the systemd journal.

```json
{
  "type": "log_entry",
  "times": [
    {"role": "logged", "raw": 1700000800000000, "encoding": "unix_microseconds", "utc": "2023-11-14T22:26:40Z"}
  ],
  "parties": [],
  "text": "Synthetic service started",
  "files": [],
  "attrs": {
    "log_format": "journald", "level": "info", "level_as_stored": "6", "provider": "exampled",
    "host": "example-host", "process": {"pid": 42, "name": "exampled", "path": "/usr/bin/exampled"},
    "user_id": "1000", "record_number": "9001"
  },
  "sources": [{"path": "var/log/journal/example/system.journal"}],
  "locator": "file=journal.json;line=9",
  "raw": {"__REALTIME_TIMESTAMP": "1700000800000000", "__SEQNUM": "9001", "PRIORITY": "6", "SYSLOG_IDENTIFIER": "exampled",
          "MESSAGE": "Synthetic service started", "_PID": "42", "_COMM": "exampled", "_EXE": "/usr/bin/exampled",
          "_UID": "1000", "_HOSTNAME": "example-host"}
}
```

Version **0.1.0** · Schema: `schemas/0.1/log_entry.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"log_entry"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | When the entry was logged. The role recorded means when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened |
| `times[].role` | yes |  | `logged`, `occurred`, `recorded`, `x-…` | Which moment the time describes, e.g. logged = the time in the log line |
| `parties` | yes |  | array of [Party](#party) | Accounts the entry names, e.g. who logged on. Usually empty |
| `parties[].role` | yes |  | `user`, `actor`, `target`, `x-…` | Role in this entry, e.g. user = the account the entry names |
| `text` | no | yes | string | The log message as stored or as rendered by the tool |
| `files` | yes |  | array of [File reference](#file-reference) | Files of the entry, e.g. the log file. Usually empty |
| `files[].role` | yes |  | `source`, `x-…` | What the file is for the entry, e.g. source = the log file |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.log_format` | yes |  | `evtx`, `journald`, `unified_log`, `syslog`, `logcat`, `text`, `other` | Kind of log, e.g. evtx = Windows event log |
| `attrs.level` | no | yes | `critical`, `error`, `warning`, `notice`, `info`, `debug`, `trace`, `unknown` | Normalized level; the mapping MUST be documented by the producer |
| `attrs.level_as_stored` | no | yes | string | Severity exactly as stored, e.g. info. The normalized value is in level |
| `attrs.event_id` | no | yes | string | Event id as stored, e.g. EVTX EventID, journald MESSAGE_ID |
| `attrs.provider` | no | yes | string | Emitting component, e.g. EVTX Provider, journald SYSLOG_IDENTIFIER, unified log subsystem, logcat tag |
| `attrs.channel` | no | yes | string | Log or category, e.g. EVTX Channel, unified log category, syslog facility |
| `attrs.host` | no | yes | string | Computer or host name as stored |
| `attrs.process` | no | yes | object | The process that wrote the entry |
| `attrs.process.pid` | no | yes | integer, ≥ 0 | Process id, e.g. 42 |
| `attrs.process.tid` | no | yes | integer, ≥ 0 | Thread id, e.g. 7 |
| `attrs.process.name` | no | yes | string | Name of the process, e.g. exampled |
| `attrs.process.path` | no | yes | string | Path of the program, e.g. /usr/bin/exampled |
| `attrs.user_name` | no | yes | string | User name as stored or resolved by the tool |
| `attrs.user_id` | no | yes | string | SID, UID or other user id as stored |
| `attrs.boot_id` | no | yes | string | Boot or session id, e.g. journald _BOOT_ID, unified log boot UUID |
| `attrs.record_number` | no | yes | string | Sequence number as stored, e.g. EVTX EventRecordID, journald __SEQNUM |
| `attrs.description` | no | yes | string | Interpretation added by the tool, not part of the log (e.g. EvtxECmd MapDescription) |
| `attrs.recovered` | no | yes | boolean | The tool recovered the entry from slack or unallocated space |
| `attrs.synced` | no | yes | boolean | true if the source marks the entry as synced from another device (e.g. Safari history origin, knowledgeC/Biome sync); null = not stated |
| `attrs.source_device` | no | yes | string | Identifier of the device the entry originated on, as stored, if the source names one |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the entry as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `event`

Something that happened at a time and fits no more specific type (web_visit, app_usage, log_entry, call, message, location), e.g. screen lock, power, connectivity or notification events, web searches and downloads, as delivered by a plugin in records.jsonl.

**Example.** The charger was plugged in at 80 percent battery.

```json
{
  "type": "event",
  "times": [
    {"role": "occurred", "raw": 1700000900, "encoding": "unix_seconds", "utc": "2023-11-14T22:28:20Z"}
  ],
  "parties": [],
  "files": [],
  "attrs": {
    "category": "power", "subject": "battery", "state_as_stored": "Plugged In", "value": 80
  },
  "sources": [{"path": "data/system/example/power.db", "tables": ["battery"], "row": "id: 640"}],
  "locator": "table=battery;rowid=640",
  "raw": {"rowid": 640, "time": 1700000900, "state": "Plugged In", "percent": 80}
}
```

Version **0.1.0** · Schema: `schemas/0.1/event.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"event"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | When the event happened, or its start and end. The role recorded means when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened |
| `times[].role` | yes |  | `occurred`, `start`, `end`, `first_seen`, `last_seen`, `recorded`, `x-…` | Which moment the time describes, e.g. occurred = the event happened |
| `parties` | yes |  | array of [Party](#party) | Accounts or persons the event names. Usually empty |
| `parties[].role` | yes |  | `user`, `actor`, `target`, `x-…` | Role in this event, e.g. actor = who triggered it |
| `text` | no | yes | string | Text of the event, e.g. the body of a notification. Empty for most events |
| `files` | yes |  | array of [File reference](#file-reference) | Files of the event, e.g. the picture of a notification. Usually empty |
| `files[].role` | yes |  | `attachment`, `thumbnail`, `source`, `x-…` | What the file is for the event, e.g. attachment |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.category` | yes |  | `device_state`, `power`, `connectivity`, `notification`, `media_playback`, `search`, `download`, `security`, `account`, `system`, `other`, `x-…` | Fixed list; producer-specific categories as x-<producer>.<name> |
| `attrs.subject` | no | yes | string | What the event is about, e.g. screen, battery, wifi, bluetooth, an app id |
| `attrs.state_as_stored` | no | yes | string | State or action exactly as stored, e.g. Locked, Plugged In |
| `attrs.value` | no | yes | boolean or number or string | Value as stored, e.g. battery percent, search term |
| `attrs.url` | no | yes | string | URL that belongs to the event, e.g. of a download: https://example.invalid/file.zip |
| `attrs.title` | no | yes | string | Title as stored, e.g. of a notification: New message |
| `attrs.app` | no | yes | string | Bundle or package id of the app, if known |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.user` | no | yes | string | User or account name as stored |
| `attrs.outcome` | no | yes | string | Result as stored, e.g. success, failure |
| `attrs.count` | no | yes | integer, ≥ 0 | Repetition count as stated by the source |
| `attrs.synced` | no | yes | boolean | true if the source marks the entry as synced from another device (e.g. Safari history origin, knowledgeC/Biome sync); null = not stated |
| `attrs.source_device` | no | yes | string | Identifier of the device the entry originated on, as stored, if the source names one |
| `attrs.deleted` | no | yes | boolean | true if the tool reports the entry as deleted, false if it reports it as not deleted, null if it does not say |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `finding`

A result of an analysis or rule, e.g. a crypto hit, keyword hit or rule match, as delivered by a plugin in records.jsonl.

**Example.** A keyword hit in a message; `records` names the message.

```json
{
  "type": "finding",
  "times": [
    {"role": "detected", "raw": "2026-12-20T16:40:00Z", "encoding": "iso8601", "utc": "2026-12-20T16:40:00Z"}
  ],
  "parties": [],
  "text": "Keyword 'picture' found in a message",
  "files": [],
  "attrs": {
    "category": "keyword", "value": "picture", "rule": "example-keywords", "rule_version": "1.2", "confidence": 1,
    "records": ["3f7a4fb5ae98d2eb9a3fba3d85ab7e6c"]
  },
  "locator": "table=hits;rowid=5",
  "raw": {"rowid": 5, "list": "example-keywords 1.2", "keyword": "picture", "table": "messages", "row": 4711,
          "found": "2026-12-20T16:40:00Z"}
}
```

Version **0.1.0** · Schema: `schemas/0.1/finding.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"finding"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp) | When the tool made the finding, or when the thing it found happened |
| `times[].role` | yes |  | `detected`, `occurred`, `x-…` | Which moment the time describes, e.g. detected = the tool found it |
| `parties` | yes |  | array of [Party](#party) | Persons the finding is about. Usually empty |
| `parties[].role` | yes |  | `subject`, `mentioned`, `x-…` | Role in this finding, e.g. subject = the party the finding is about |
| `text` | yes | yes | string, non-empty | Short text describing the finding |
| `files` | yes |  | array of [File reference](#file-reference) | Files the finding refers to, e.g. the evidence file or a report |
| `files[].role` | yes |  | `evidence`, `report`, `x-…` | evidence = file the finding refers to |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Fields of this record type, one per row below |
| `attrs.category` | yes |  | string, non-empty | Lowercase category, e.g. crypto_address, keyword, rule_match |
| `attrs.confidence` | no | yes | number, 0 to 1 | How sure the tool is, from 0 to 1, e.g. 0.87 |
| `attrs.records` | no |  | array of record_id (32 hex) | record_ids of linked records |
| `attrs.rule` | no | yes | string | Name of the rule, keyword list or detector |
| `attrs.rule_version` | no | yes | string | Version of the rule, keyword list or detector, e.g. 1.2 |
| `attrs.value` | no | yes | string | Matched value, e.g. the keyword or address |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `other`

A record without a better type, e.g. a table row the importer does not map, as delivered by a plugin in records.jsonl.

**Example.** A row of a settings table, for which there is no better type.

```json
{
  "type": "other",
  "times": [
    {"role": "x-modified", "raw": 1700001000, "encoding": "unix_seconds", "utc": "2023-11-14T22:30:00Z"}
  ],
  "parties": [],
  "files": [],
  "attrs": {"table": "settings"},
  "sources": [{"path": "data/data/com.example.chat/databases/chat.db", "tables": ["settings"], "row": "_id: 2"}],
  "locator": "table=settings;rowid=2",
  "raw": {"rowid": 2, "key": "theme", "value": "dark", "modified": 1700001000}
}
```

Version **0.1.0** · Schema: `schemas/0.1/other.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"other"` | Record type; decides which fields attrs can have |
| `locator` | yes |  | string, non-empty | Technical field: position of the record in the imported file, e.g. table=messages;rowid=4711. The record id is computed from it (spec section 5.2) |
| `times` | yes |  | array of [Timestamp](#timestamp) | When: all times the tool states for the record |
| `parties` | yes |  | array of [Party](#party) | Who: persons or accounts the record names |
| `text` | no | yes | string | What: the text of the record, if it has one |
| `files` | yes |  | array of [File reference](#file-reference) | Files that belong to the record |
| `sources` | no |  | array of object | Way back to the evidence: where the item was in the acquisition, e.g. row _id: 7 of table message in chat.db on the phone, only as stated by the tool (spec section 5.1) |
| `sources[].path` | no |  | string, non-empty | Path of the source file as the tool states it |
| `sources[].tables` | no |  | array of string, non-empty, at least 1 | Database tables the tool names for this file |
| `sources[].row` | no |  | string, non-empty | Row with the name of its key, as the tool states it, e.g. _id: 7 |
| `sources[].offset` | no |  | integer, ≥ 0 | Offset as the tool states it. Not a statement that the record starts there |
| `sources[].position` | no |  | string, non-empty | Position exactly as the tool states it, if the other fields do not hold all of it, e.g. an XPath or JSON path |
| `attrs` | yes |  | object | Any fields; for this type there is no fixed list |
| `raw` | yes |  | object | The complete record as the tool delivered it, with the tool's own field names, e.g. {"rowid": 4711, "date": 1700000000} |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3.2). Optional if the run has exactly one device, required if it has several, absent if it has none. |

## Shared objects

### Timestamp

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `role` | yes |  | string | Which moment the time describes, e.g. sent |
| `raw` | yes |  | number or string | The time exactly as stored, e.g. 1700000000 |
| `encoding` | yes |  | string | How raw is to be read, a name from timestamp-encodings.json, e.g. unix_seconds |
| `utc` | no | yes | string | The time converted to UTC, e.g. 2023-11-14T22:13:20Z; null if it cannot be converted |
| `tz_assumed` | no | yes | string | Zone applied to a local-time value; unknown = local time whose zone is not known, utc is then null or absent (spec section 4.4) |
| `precision` | no | yes | `s`, `ms`, `us`, `ns`, `min`, `day` | Smallest unit the value states, e.g. s = to the second, day = only a date |
| `source_note` | no | yes | string | Remark by the importer on where the value comes from, e.g. already converted to UTC by the tool |

Additional rules:

- If `tz_assumed` = `"unknown"`: `utc` is null or absent.

### Party

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `role` | yes |  | string | What the party did in this record, e.g. from = sender |
| `kind` | yes |  | `phone`, `email`, `user_id`, `handle`, `name`, `other` | What value is, e.g. phone for a phone number |
| `value` | yes |  | string, non-empty | The number, address, id or name as stored, e.g. +999 0000001 |
| `value_norm` | no | yes | string | value in a uniform spelling, for comparing, e.g. +9990000001 |
| `display_name` | no | yes | string | Name shown for the party, e.g. Synthetic Person |
| `is_self` | no | yes | boolean | true if the party is the owner of the device or account, false if not, null if not known |

### File reference

One file that belongs to a record (spec section 4.3). Either its content is in the package under files/<sha256>, or missing says why it is not.

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `role` | yes |  | string | What the file is for the record, e.g. attachment |
| `sha256` | no | yes | SHA-256 (64 hex) | Names the content in files/<sha256>. For a missing file: hash as stated by the source, if any |
| `missing` | no |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | Only if the content is not in the package. not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `original_path` | no | yes | string | Path of this file on the source, only as stated by the tool; never a source of the record |
| `name` | no | yes | string | Missing file: name as stored. For a file in the package the name is in files.jsonl |
| `url` | no | yes | string | Missing file: URL as stored; never fetched |
| `mime` | no | yes | string | Missing file: MIME type as stated by the source |
| `size` | no | yes | integer, ≥ 0 | Missing file: size in bytes as stated by the source |

Additional rules:

- At least one of: `sha256` present; **or** `missing` present.

### Provenance

Spec section 5.2. Added by the host when a run is committed; plugins do not deliver it.

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `source_sha256` | yes |  | SHA-256 (64 hex) | SHA-256 of the imported file the record was read from |
| `locator` | yes |  | string, non-empty | Where in that file the record was read, same value as locator of the record, e.g. table=messages;rowid=4711 |
| `tool` | yes | yes | string | Tool that produced the imported file, e.g. ExampleTool; null if not known |
| `tool_version` | yes | yes | string | Version of that tool as it states it, e.g. 1.0; null if not known |
| `plugin` | yes |  | string, non-empty | Importer that read the file, e.g. example-importer |
| `plugin_version` | yes |  | string, non-empty | Version of the importer, e.g. 0.1.0 |
| `run_id` | yes |  | UUID | Run (import) the record came in with, e.g. 0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e |
| `x-<producer>.<field>` | no |  | any | Producer extension field |

### Name and version

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `name` | yes |  | string, non-empty | Name of the program, e.g. ExampleTool |
| `version` | yes | yes | string | Version as the program states it, e.g. 1.0; null if not known |

### Host fields

Fields the host adds to a record before it is stored in a container (spec section 5.2). Validate stored records against the record type schema and this definition.

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `record_id` | yes |  | record_id (32 hex) | Id of the record, computed from source_sha256, locator and type, e.g. 3f7a4fb5ae98d2eb9a3fba3d85ab7e6c. Importing the same file again gives the same id |
| `run_id` | yes |  | UUID | Run (import) the record came in with, e.g. 0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e |
| `provenance` | yes |  | [Provenance](#provenance) | Which imported file, tool and importer the record came from, e.g. ExampleTool 1.0 read by example-importer 0.1.0 |

## Package files

### manifest.json

Package identity, runs and the hashes needed to verify them (spec sections 3.2 and 9.1). Runs form a hash chain: entry_hash = SHA-256 over the run entry without entry_hash, serialized as canonical JSON (RFC 8785) [Proposal]; prev_hash = entry_hash of the previous run, null for the first.

Version **0.1.0** · Schema: `schemas/0.1/manifest.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `format` | yes |  | `"arca"` | Marks the folder as an ARCA package; always arca |
| `format_version` | yes |  | `"0.1"` | Version of ARCA the package follows, e.g. 0.1 |
| `package_id` | yes |  | UUID | Unique id of the package, e.g. 0193f4b2-6c1e-7a3d-9f20-5b8e2c1d4a77 |
| `title` | yes |  | string | Readable name of the package, e.g. Synthetic test case 01 |
| `created_utc` | yes |  | UTC date-time (…Z) | When the package was created, e.g. 2026-12-20T17:00:00Z |
| `origin` | yes | yes | object | For a package derived from another (e.g. a selection): the source package_id and its latest entry_hash |
| `runs` | yes |  | array of object | The imports in this package, one entry per import |
| `runs[].run_id` | yes |  | UUID | Unique id of the run, e.g. 0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e |
| `runs[].kind` | yes |  | string, pattern `^[a-z][a-z0-9_-]*$` | Kind of run, e.g. import. |
| `runs[].plugin` | yes |  | [Name and version](#name-and-version) | The importer that read the input, e.g. example-importer 0.1.0 |
| `runs[].tool` | yes | yes | [Name and version](#name-and-version) | Tool that produced the input, as reported by the input; null if there is none |
| `runs[].host` | yes |  | [Name and version](#name-and-version) | The application that wrote the package, e.g. ExampleHost 1.0; it can be the importer itself |
| `runs[].started_utc` | yes |  | UTC date-time (…Z) | When the run started, e.g. 2026-12-20T17:01:00Z |
| `runs[].finished_utc` | yes |  | UTC date-time (…Z) | When the run ended, e.g. 2026-12-20T17:09:30Z |
| `runs[].operator` | yes | yes | string | Who ran the import, e.g. analyst01; null if not stated |
| `runs[].devices` | no |  | array of object | Devices or data sources in the run's input, each device_id once; empty if the run has none. A record names its device with device_id; with exactly one device it MAY omit it. |
| `runs[].devices[].device_id` | yes |  | string, non-empty | Short id of the device inside the package, e.g. dev-01. Records refer to it |
| `runs[].devices[].label` | no | yes | string | Readable name of the device, e.g. Phone A |
| `runs[].devices[].identifiers` | no | yes | object | Identifiers as reported, e.g. serial number or IMEI; values as strings |
| `runs[].devices[].evidence_ref` | no | yes | string | Exhibit or evidence item number as the lab uses it, free text in any scheme; null if not known |
| `runs[].devices[].acquisition` | no | yes | object | The acquisition (extraction or image) of this device the input was made from, as the input states it or as given by hand at import; null if not known (spec section 3.2) |
| `runs[].devices[].acquisition.name` | no | yes | string | Name of the acquisition, e.g. its file name phone_a.zip |
| `runs[].devices[].acquisition.sha256` | no | yes | SHA-256 (64 hex) | SHA-256 of the acquisition, as stated in the input or the acquisition report |
| `runs[].devices[].acquisition.md5` | no | yes | MD5 (32 hex) | MD5 of the acquisition, if that is what is stated |
| `runs[].devices[].acquisition.sha1` | no | yes | SHA-1 (40 hex) | SHA-1 of the acquisition, if that is what is stated |
| `runs[].devices[].acquisition.type` | no | yes | string | Type of the acquisition as stated, e.g. full file system |
| `runs[].devices[].acquisition.time` | no | yes | [Timestamp](#timestamp) | When the acquisition was made, e.g. 2026-12-18T09:30:00Z |
| `runs[].devices[].acquisition.time.role` | yes |  | `"acquired"` | Always acquired |
| `runs[].devices[].acquisition.tool` | no | yes | [Name and version](#name-and-version) | Tool the acquisition was made with, e.g. ExampleAcquire 3.1 |
| `runs[].devices[].parent_device_id` | no | yes | string | device_id of a device this one belongs to, e.g. a SIM or memory card in a phone; it MUST be a device of the package. null: the device stands on its own |
| `runs[].devices[].x-<producer>.<field>` | no |  | any | Producer extension field |
| `runs[].inputs` | yes |  | array of object | The files that were imported, e.g. the export of the tool |
| `runs[].inputs[].name` | yes |  | string, non-empty | File name of the input, e.g. export.db |
| `runs[].inputs[].size` | yes |  | integer, ≥ 0 | Size of the input in bytes, e.g. 104857600 |
| `runs[].inputs[].sha256` | yes |  | SHA-256 (64 hex) | SHA-256 of the input, to recognize the file again |
| `runs[].inputs[].md5` | no | yes | MD5 (32 hex) | Only when supplied, for comparison with tool reports |
| `runs[].inputs[].sha1` | no | yes | SHA-1 (40 hex) | Only when supplied, for comparison with tool reports |
| `runs[].selection` | no | yes | object | Set if the run took only a part of its input (spec section 9.2); absent or null = everything the plugin supports |
| `runs[].counts` | yes |  | object | How much the run stored, for checking completeness |
| `runs[].counts.records` | yes |  | integer, ≥ 0 | Number of stored records, e.g. 1250000 |
| `runs[].counts.files` | yes |  | integer, ≥ 0 | Number of stored files, e.g. 84000 |
| `runs[].counts.rejected` | yes |  | integer, ≥ 0 | Number of lines in rejected.jsonl, e.g. 12 |
| `runs[].prev_hash` | yes | yes | SHA-256 (64 hex) | entry_hash of the previous run in the manifest; null for the first run |
| `runs[].containers` | yes |  | array of object, at least 1 | The ZIP files this run wrote, e.g. containers/r-0193f4b3-000.zip |
| `runs[].containers[].name` | yes |  | string, pattern `^containers/r-[0-9a-f-]+-[0-9]{3}\.zip$` | Segment path relative to the package root |
| `runs[].containers[].size` | yes |  | integer, ≥ 0 | Size of the ZIP file in bytes, e.g. 3758096384 |
| `runs[].containers[].sha256` | yes |  | SHA-256 (64 hex) | SHA-256 of the ZIP file, to detect changes |
| `runs[].entry_hash` | yes |  | SHA-256 (64 hex) | SHA-256 over this run entry, to detect changes (spec section 9.1) |
| `signatures` | yes |  | array of object | Detached signatures over the latest entry_hash, algorithm and key identifier per entry [Proposal]. |
| `signatures[].algorithm` | yes |  | string, non-empty | Signature method, e.g. ed25519 |
| `signatures[].key_id` | yes |  | string, non-empty | Name of the key the signature was made with, e.g. lab-key-01 |

### run.json (container entry)

The run's manifest entry as stored in run.json inside each container segment (spec section 3.3): the entry without container hashes. Because entry_hash covers the containers, run.json carries neither 'containers' nor 'entry_hash'. $defs/core holds the fields shared with the manifest run entry.

Version **0.1.0** · Schema: `schemas/0.1/run.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `run_id` | yes |  | UUID | Unique id of the run, e.g. 0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e |
| `kind` | yes |  | string, pattern `^[a-z][a-z0-9_-]*$` | Kind of run, e.g. import. |
| `plugin` | yes |  | [Name and version](#name-and-version) | The importer that read the input, e.g. example-importer 0.1.0 |
| `tool` | yes | yes | [Name and version](#name-and-version) | Tool that produced the input, as reported by the input; null if there is none |
| `host` | yes |  | [Name and version](#name-and-version) | The application that wrote the package, e.g. ExampleHost 1.0; it can be the importer itself |
| `started_utc` | no |  | UTC date-time (…Z) | When the run started, e.g. 2026-12-20T17:01:00Z |
| `finished_utc` | no |  | UTC date-time (…Z) | When the run ended, e.g. 2026-12-20T17:09:30Z |
| `operator` | no | yes | string | Who ran the import, e.g. analyst01; null if not stated |
| `devices` | no |  | array of object | Devices or data sources in the run's input, each device_id once; empty if the run has none. A record names its device with device_id; with exactly one device it MAY omit it. |
| `devices[].device_id` | yes |  | string, non-empty | Short id of the device inside the package, e.g. dev-01. Records refer to it |
| `devices[].label` | no | yes | string | Readable name of the device, e.g. Phone A |
| `devices[].identifiers` | no | yes | object | Identifiers as reported, e.g. serial number or IMEI; values as strings |
| `devices[].evidence_ref` | no | yes | string | Exhibit or evidence item number as the lab uses it, free text in any scheme; null if not known |
| `devices[].acquisition` | no | yes | object | The acquisition (extraction or image) of this device the input was made from, as the input states it or as given by hand at import; null if not known (spec section 3.2) |
| `devices[].acquisition.name` | no | yes | string | Name of the acquisition, e.g. its file name phone_a.zip |
| `devices[].acquisition.sha256` | no | yes | SHA-256 (64 hex) | SHA-256 of the acquisition, as stated in the input or the acquisition report |
| `devices[].acquisition.md5` | no | yes | MD5 (32 hex) | MD5 of the acquisition, if that is what is stated |
| `devices[].acquisition.sha1` | no | yes | SHA-1 (40 hex) | SHA-1 of the acquisition, if that is what is stated |
| `devices[].acquisition.type` | no | yes | string | Type of the acquisition as stated, e.g. full file system |
| `devices[].acquisition.time` | no | yes | [Timestamp](#timestamp) | When the acquisition was made, e.g. 2026-12-18T09:30:00Z |
| `devices[].acquisition.time.role` | yes |  | `"acquired"` | Always acquired |
| `devices[].acquisition.tool` | no | yes | [Name and version](#name-and-version) | Tool the acquisition was made with, e.g. ExampleAcquire 3.1 |
| `devices[].parent_device_id` | no | yes | string | device_id of a device this one belongs to, e.g. a SIM or memory card in a phone; it MUST be a device of the package. null: the device stands on its own |
| `devices[].x-<producer>.<field>` | no |  | any | Producer extension field |
| `inputs` | yes |  | array of object | The files that were imported, e.g. the export of the tool |
| `inputs[].name` | yes |  | string, non-empty | File name of the input, e.g. export.db |
| `inputs[].size` | yes |  | integer, ≥ 0 | Size of the input in bytes, e.g. 104857600 |
| `inputs[].sha256` | yes |  | SHA-256 (64 hex) | SHA-256 of the input, to recognize the file again |
| `inputs[].md5` | no | yes | MD5 (32 hex) | Only when supplied, for comparison with tool reports |
| `inputs[].sha1` | no | yes | SHA-1 (40 hex) | Only when supplied, for comparison with tool reports |
| `selection` | no | yes | object | Set if the run took only a part of its input (spec section 9.2); absent or null = everything the plugin supports |
| `counts` | yes |  | object | How much the run stored, for checking completeness |
| `counts.records` | yes |  | integer, ≥ 0 | Number of stored records, e.g. 1250000 |
| `counts.files` | yes |  | integer, ≥ 0 | Number of stored files, e.g. 84000 |
| `counts.rejected` | yes |  | integer, ≥ 0 | Number of lines in rejected.jsonl, e.g. 12 |
| `prev_hash` | no | yes | SHA-256 (64 hex) | entry_hash of the previous run in the manifest; null for the first run |

### files.jsonl line

One name of one file, as delivered in files.jsonl (spec section 3.3). The content is stored under files/<sha256>; one content can have many names, so the same sha256 MAY appear on several lines. File system times use the timestamp object.

Version **0.1.0** · Schema: `schemas/0.1/files-line.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `device_id` | no |  | string, non-empty | Device the file name belongs to, one of the run's devices; same rules as for records (spec section 3.2) |
| `sha256` | yes |  | SHA-256 (64 hex) | SHA-256 of the content; the stored file has this name |
| `size` | yes |  | integer, ≥ 0 | Size of the content in bytes, e.g. 204800 |
| `name` | yes |  | string, non-empty | File name as found |
| `original_path` | no | yes | string | Path on the source, as reported; null if unknown (e.g. carved) |
| `mime` | no | yes | string | MIME type of the file, e.g. image/jpeg |
| `md5` | no | yes | MD5 (32 hex) | MD5 of the content, e.g. for comparison with tool reports |
| `sha1` | no | yes | SHA-1 (40 hex) | SHA-1 of the content, e.g. for comparison with tool reports |
| `times` | no |  | array of [Timestamp](#timestamp) | File system times of the file, e.g. created and modified |
| `times[].role` | yes |  | `created`, `modified`, `accessed`, `changed`, `added`, `deleted`, `x-…` | Which file system time it is, e.g. modified = the content was last changed |
| `deleted` | no | yes | boolean | true if the tool reports the file as deleted, false if it reports it as not deleted, null if it does not say |
| `locator` | no | yes | string | Position of the file in its input, scheme defined per plugin |
| `run_id` | no |  | UUID | Run (import) the file came in with, e.g. 0193f4b3-0a11-7c42-8d5e-1f2a3b4c5d6e |
| `provenance` | no |  | [Provenance](#provenance) | Which imported file, tool and importer the file came from, e.g. ExampleTool 1.0 read by example-importer 0.1.0 |
| `x-<producer>.<field>` | no |  | any | Producer extension field |

### log line

One line of log.jsonl (spec section 3.3).

Version **0.1.0** · Schema: `schemas/0.1/log-line.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `ts_utc` | yes |  | UTC date-time (…Z) | When the line was written, e.g. 2026-12-20T17:01:05Z |
| `level` | yes |  | `debug`, `info`, `warning`, `error` | Severity, e.g. warning |
| `msg` | yes |  | string | The log message, e.g. 12 lines rejected |
| `progress` | no | yes | number, 0 to 1 | Fraction done, 0 to 1 |

### rejected.jsonl line

A plugin output line the host rejected during validation, with the reason (spec section 3.3).

Version **0.1.0** · Schema: `schemas/0.1/rejected-line.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `file` | yes |  | string, non-empty | Output file the line came from, e.g. records.jsonl |
| `line_number` | yes |  | integer, ≥ 1 | Number of the line in that file, starting at 1, e.g. 4711 |
| `line` | yes |  | string | The rejected line exactly as delivered |
| `reason` | yes |  | string, non-empty | Why the line was rejected, e.g. locator is missing |

## Timestamp encodings

Registered values for timestamp.encoding (spec section 4.4) [Proposal]. A timestamp with an encoding not listed here keeps raw and leaves utc empty. All examples describe 2023-01-01T17:40:00Z.

Version **0.1.0** · Registry: `schemas/0.1/timestamp-encodings.json`

| Name | Raw | Epoch | Unit | Description |
| --- | --- | --- | --- | --- |
| `unix_seconds` | number | 1970-01-01T00:00:00Z | s | Seconds since the Unix epoch. Fractional values allowed. |
| `unix_milliseconds` | number | 1970-01-01T00:00:00Z | ms | Milliseconds since the Unix epoch. |
| `unix_microseconds` | number | 1970-01-01T00:00:00Z | us | Microseconds since the Unix epoch. |
| `unix_nanoseconds` | number | 1970-01-01T00:00:00Z | ns | Nanoseconds since the Unix epoch. |
| `apple_cocoa_seconds` | number | 2001-01-01T00:00:00Z | s | Seconds since 2001-01-01T00:00:00Z (Apple Cocoa / Core Data reference date). Fractional values allowed. |
| `apple_cocoa_nanoseconds` | number | 2001-01-01T00:00:00Z | ns | Nanoseconds since 2001-01-01T00:00:00Z. |
| `windows_filetime` | number | 1601-01-01T00:00:00Z | 100ns | 100-nanosecond intervals since 1601-01-01T00:00:00Z (Windows FILETIME). |
| `webkit_microseconds` | number | 1601-01-01T00:00:00Z | us | Microseconds since 1601-01-01T00:00:00Z (WebKit / Chromium time). |
| `iso8601` | string |  |  | ISO 8601 / RFC 3339 text. If the text carries no offset, tz_assumed states the zone applied, or unknown if none is applied. |
| `text` | string |  |  | Local date and time text read with a strftime-style pattern; tz_assumed states the zone applied, or unknown if none is applied. The timestamp object has no field for the pattern yet. |
