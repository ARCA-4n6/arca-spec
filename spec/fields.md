# ARCA field reference

Generated from the JSON Schemas in `schemas/0.1/` by `tools/gen_field_docs.py`. Do not edit by hand; change the schema and regenerate. This file has no version of its own: every section states the version of the schema it was generated from.

**How to read the tables.** *Required* = yes: the field MUST be present whenever its parent object is present. *Required* = yes with "at least N" in *Values*: the array MUST be present and hold at least N items. *Null* = yes: the value MAY be `null`; this does not make the field optional. `x-…` values and `x-<producer>.<field>` fields are producer extensions. *Additional rules* list requirements that depend on several fields.

## Record types

Every record also carries the fields the host adds when it commits a run, see [Host fields](#host-fields).

### `message`

A single message in any messaging service or e-mail, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/message.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"message"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp) |  |
| `times[].role` | yes |  | `message`, `sent`, `received`, `read`, `delivered`, `played`, `edited`, `deleted`, `expires`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `from`, `to`, `cc`, `bcc`, `mentioned`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `attachment`, `thumbnail`, `voice_note`, `sticker`, `avatar` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `attachment`, `thumbnail`, `voice_note`, `sticker`, `avatar` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.direction` | yes |  | `incoming`, `outgoing`, `unknown` |  |
| `attrs.service` | no | yes | string | Lowercase service name, e.g. sms, mms, rcs, imessage, whatsapp, signal, telegram, email |
| `attrs.app` | no | yes | string | Bundle or package id of the app, if known |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.kind` | no | yes | `text`, `media`, `location`, `contact`, `call_event`, `system`, `other` |  |
| `attrs.thread` | no | yes | object |  |
| `attrs.thread.id` | no | yes | string |  |
| `attrs.thread.label` | no | yes | string |  |
| `attrs.thread.is_group` | no | yes | boolean |  |
| `attrs.source_message_id` | no | yes | string | The app's own id, e.g. a GUID |
| `attrs.reply_to` | no | yes | string | source_message_id of the message replied to |
| `attrs.status` | no | yes | `draft`, `pending`, `sent`, `delivered`, `read`, `failed`, `unknown` |  |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.edited` | no | yes | boolean |  |
| `attrs.forwarded` | no | yes | boolean |  |
| `attrs.subject` | no | yes | string |  |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `call`

A phone or VoIP call, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/call.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"call"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp) |  |
| `times[].role` | yes |  | `start`, `connected`, `end`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `from`, `to`, `participant`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `recording`, `voicemail`, `avatar`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `recording`, `voicemail`, `avatar`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.direction` | no | yes | `incoming`, `outgoing`, `unknown` | From the device owner's point of view |
| `attrs.duration_s` | no | yes | number, ≥ 0 | Duration in seconds as stated by the source |
| `attrs.service` | no | yes | string | Lowercase service name, e.g. phone, facetime, whatsapp, signal |
| `attrs.app` | no | yes | string | Bundle or package id of the app, if known |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.status` | no | yes | `answered`, `missed`, `rejected`, `blocked`, `cancelled`, `failed`, `unknown` |  |
| `attrs.media` | no | yes | `audio`, `video`, `unknown` |  |
| `attrs.is_group` | no | yes | boolean |  |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_call_id` | no | yes | string | The app's own id for the call |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `contact`

An entry in an address book or an app's contact list, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/contact.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"contact"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp) |  |
| `times[].role` | yes |  | `created`, `modified`, `last_contacted`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `contact`, `owner`, `x-…` | contact = identifier of the contact; owner = owner of the address book |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `avatar`, `attachment`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `avatar`, `attachment`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.name` | no | yes | string | Display name as stored |
| `attrs.given_name` | no | yes | string |  |
| `attrs.family_name` | no | yes | string |  |
| `attrs.organization` | no | yes | string |  |
| `attrs.notes` | no | yes | string |  |
| `attrs.app` | no | yes | string | Bundle or package id of the app that stored the contact |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.account` | no | yes | string | Account the contact belongs to, as stored |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_contact_id` | no | yes | string | The app's own id for the contact |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `location`

A position, normally at a point in time, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/location.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"location"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp) |  |
| `times[].role` | yes |  | `recorded`, `start`, `end`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `owner`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `source`, `thumbnail`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `source`, `thumbnail`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.latitude` | yes |  | number, -90 to 90 | WGS 84, decimal degrees |
| `attrs.longitude` | yes |  | number, -180 to 180 | WGS 84, decimal degrees |
| `attrs.accuracy_m` | no | yes | number, ≥ 0 | Horizontal accuracy in metres as stated by the source |
| `attrs.altitude_m` | no | yes | number |  |
| `attrs.speed_mps` | no | yes | number |  |
| `attrs.heading_deg` | no | yes | number |  |
| `attrs.fix_source` | no | yes | `gps`, `gnss`, `wifi`, `cell`, `ip`, `exif`, `manual`, `other`, `unknown` | Source of the fix |
| `attrs.label` | no | yes | string | Place name or address as stored |
| `attrs.app` | no | yes | string | Bundle or package id of the app that stored the location |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `media`

A photo, video, audio file or document, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/media.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"media"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp) | Times stated inside the media or by the tool; file system times belong in files.jsonl |
| `times[].role` | yes |  | `captured`, `created`, `modified`, `added`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `owner`, `author`, `depicted`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference), at least 1 |  |
| `files[].role` | yes |  | `self`, `thumbnail`, `preview`, `sidecar`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `self`, `thumbnail`, `preview`, `sidecar`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.media_kind` | no | yes | `image`, `video`, `audio`, `document`, `other` |  |
| `attrs.mime` | no | yes | string |  |
| `attrs.width` | no | yes | integer, ≥ 0 |  |
| `attrs.height` | no | yes | integer, ≥ 0 |  |
| `attrs.duration_s` | no | yes | number, ≥ 0 |  |
| `attrs.camera_make` | no | yes | string |  |
| `attrs.camera_model` | no | yes | string |  |
| `attrs.latitude` | no | yes | number, -90 to 90 | WGS 84, decimal degrees, e.g. from EXIF |
| `attrs.longitude` | no | yes | number, -180 to 180 | WGS 84, decimal degrees, e.g. from EXIF |
| `attrs.app` | no | yes | string | Bundle or package id of the app that stored the media |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.album` | no | yes | string |  |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `web_visit`

A visit to a URL in a browser or web view, or the per-URL history entry of a browser (scope), as delivered by a plugin in records.jsonl. Web searches and downloads are not web_visit; use event until they get their own types.

Version **0.1.0** · Schema: `schemas/0.1/web_visit.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"web_visit"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | Time role recorded = when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened. |
| `times[].role` | yes |  | `visited`, `last_visited`, `first_visited`, `recorded`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `user`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `favicon`, `thumbnail`, `snapshot`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `favicon`, `thumbnail`, `snapshot`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.url` | yes |  | string, non-empty |  |
| `attrs.scope` | yes |  | `visit`, `url` | visit = one row per single visit (e.g. Chromium visits, Firefox moz_historyvisits, Safari history_visits); url = one row per URL with counters and last visit (e.g. Chromium urls, Firefox moz_places) |
| `attrs.title` | no | yes | string |  |
| `attrs.browser` | no | yes | string | Browser or app as stored or as named by the tool, e.g. Chrome, Safari, Firefox |
| `attrs.profile` | no | yes | string | Browser profile as stored |
| `attrs.visit_count` | no | yes | integer, ≥ 0 |  |
| `attrs.typed_count` | no | yes | integer, ≥ 0 |  |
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
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `app_usage`

Use of an app on a device: launch, focus, foreground/background change or a usage summary, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/app_usage.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"app_usage"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | Time role recorded = when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened. |
| `times[].role` | yes |  | `start`, `end`, `occurred`, `last_used`, `recorded`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `user`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `icon`, `screenshot`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `icon`, `screenshot`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.app` | yes |  | string, non-empty | Bundle id, package name or executable as stored |
| `attrs.app_name` | no | yes | string | Display name, if the source has one |
| `attrs.app_version` | no | yes | string |  |
| `attrs.activity` | yes |  | `in_focus`, `launch`, `foreground`, `background`, `stop`, `visible`, `summary`, `other` | in_focus = interval in which the app was used (start/end); launch, foreground, background, stop, visible = a single state change; summary = usage aggregated over a period (e.g. Screen Time, Android usagestats daily) |
| `attrs.activity_as_stored` | no | yes | string | Event or state value exactly as stored, e.g. MOVE_TO_FOREGROUND |
| `attrs.duration_s` | no | yes | number, ≥ 0 | Usage time in seconds as stated by the source |
| `attrs.launch_count` | no | yes | integer, ≥ 0 |  |
| `attrs.launch_reason` | no | yes | string |  |
| `attrs.component` | no | yes | string | Activity or class name inside the app, e.g. Android component |
| `attrs.period` | no | yes | `day`, `week`, `month`, `year`, `other` | Aggregation period of a summary |
| `attrs.user` | no | yes | string | Device user, Android user id or account as stored |
| `attrs.synced` | no | yes | boolean | true if the source marks the entry as synced from another device (e.g. Safari history origin, knowledgeC/Biome sync); null = not stated |
| `attrs.source_device` | no | yes | string | Identifier of the device the entry originated on, as stored, if the source names one |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

Additional rules:

- If `attrs.activity` = `"in_focus"`: `times` contains an item where `role` = `"start"`.
- If `attrs.activity` = `"summary"`: (`attrs.duration_s` present or `attrs.launch_count` present).

### `log_entry`

One entry of a system or application log (e.g. Windows event log, systemd journal, Apple unified log, syslog, logcat), as delivered by a plugin in records.jsonl. text holds the message as stored or rendered by the tool.

Version **0.1.0** · Schema: `schemas/0.1/log_entry.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"log_entry"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | Time role recorded = when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened. |
| `times[].role` | yes |  | `logged`, `occurred`, `recorded`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `user`, `actor`, `target`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `source`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `source`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.log_format` | yes |  | `evtx`, `journald`, `unified_log`, `syslog`, `logcat`, `text`, `other` |  |
| `attrs.level` | no | yes | `critical`, `error`, `warning`, `notice`, `info`, `debug`, `trace`, `unknown` | Normalized level; the mapping MUST be documented by the producer |
| `attrs.level_as_stored` | no | yes | string |  |
| `attrs.event_id` | no | yes | string | Event id as stored, e.g. EVTX EventID, journald MESSAGE_ID |
| `attrs.provider` | no | yes | string | Emitting component, e.g. EVTX Provider, journald SYSLOG_IDENTIFIER, unified log subsystem, logcat tag |
| `attrs.channel` | no | yes | string | Log or category, e.g. EVTX Channel, unified log category, syslog facility |
| `attrs.host` | no | yes | string | Computer or host name as stored |
| `attrs.process` | no | yes | object |  |
| `attrs.process.pid` | no | yes | integer, ≥ 0 |  |
| `attrs.process.tid` | no | yes | integer, ≥ 0 |  |
| `attrs.process.name` | no | yes | string |  |
| `attrs.process.path` | no | yes | string |  |
| `attrs.user_name` | no | yes | string | User name as stored or resolved by the tool |
| `attrs.user_id` | no | yes | string | SID, UID or other user id as stored |
| `attrs.boot_id` | no | yes | string | Boot or session id, e.g. journald _BOOT_ID, unified log boot UUID |
| `attrs.record_number` | no | yes | string | Sequence number as stored, e.g. EVTX EventRecordID, journald __SEQNUM |
| `attrs.description` | no | yes | string | Interpretation added by the tool, not part of the log (e.g. EvtxECmd MapDescription) |
| `attrs.recovered` | no | yes | boolean | The tool recovered the entry from slack or unallocated space |
| `attrs.synced` | no | yes | boolean | true if the source marks the entry as synced from another device (e.g. Safari history origin, knowledgeC/Biome sync); null = not stated |
| `attrs.source_device` | no | yes | string | Identifier of the device the entry originated on, as stored, if the source names one |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `event`

Something that happened at a time and fits no more specific type (web_visit, app_usage, log_entry, call, message, location), e.g. screen lock, power, connectivity or notification events, web searches and downloads, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/event.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"event"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp), at least 1 | Time role recorded = when the source wrote the entry (e.g. knowledgeC ZCREATIONDATE, Biome SEGB timestamp), as opposed to when the activity happened. |
| `times[].role` | yes |  | `occurred`, `start`, `end`, `first_seen`, `last_seen`, `recorded`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `user`, `actor`, `target`, `x-…` |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `attachment`, `thumbnail`, `source`, `x-…` |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `attachment`, `thumbnail`, `source`, `x-…` | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.category` | yes |  | `device_state`, `power`, `connectivity`, `notification`, `media_playback`, `search`, `download`, `security`, `account`, `system`, `other`, `x-…` | Fixed list; producer-specific categories as x-<producer>.<name> |
| `attrs.subject` | no | yes | string | What the event is about, e.g. screen, battery, wifi, bluetooth, an app id |
| `attrs.state_as_stored` | no | yes | string | State or action exactly as stored, e.g. Locked, Plugged In |
| `attrs.value` | no | yes | boolean or number or string | Value as stored, e.g. battery percent, search term |
| `attrs.url` | no | yes | string |  |
| `attrs.title` | no | yes | string |  |
| `attrs.app` | no | yes | string | Bundle or package id of the app, if known |
| `attrs.app_name` | no | yes | string | Display name of the app, as the source or the tool names it, e.g. WhatsApp. Not the name of the log or database the entry was read from |
| `attrs.user` | no | yes | string | User or account name as stored |
| `attrs.outcome` | no | yes | string | Result as stored, e.g. success, failure |
| `attrs.count` | no | yes | integer, ≥ 0 | Repetition count as stated by the source |
| `attrs.synced` | no | yes | boolean | true if the source marks the entry as synced from another device (e.g. Safari history origin, knowledgeC/Biome sync); null = not stated |
| `attrs.source_device` | no | yes | string | Identifier of the device the entry originated on, as stored, if the source names one |
| `attrs.deleted` | no | yes | boolean |  |
| `attrs.deleted_how` | no | yes | string | e.g. recoverable, carved, wal, as reported by the tool |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `finding`

A result of an analysis or rule, e.g. a crypto hit, keyword hit or rule match, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/finding.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"finding"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp) |  |
| `times[].role` | yes |  | `detected`, `occurred`, `x-…` |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `parties[].role` | yes |  | `subject`, `mentioned`, `x-…` |  |
| `text` | yes | yes | string, non-empty | Short text describing the finding |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `files[].role` | yes |  | `evidence`, `report`, `x-…` | evidence = file the finding refers to |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | `evidence`, `report`, `x-…` | evidence = file the finding refers to |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `attrs.category` | yes |  | string, non-empty | Lowercase category, e.g. crypto_address, keyword, rule_match |
| `attrs.confidence` | no | yes | number, 0 to 1 |  |
| `attrs.records` | no |  | array of record_id (32 hex) | record_ids of linked records |
| `attrs.rule` | no | yes | string | Name of the rule, keyword list or detector |
| `attrs.rule_version` | no | yes | string |  |
| `attrs.value` | no | yes | string | Matched value, e.g. the keyword or address |
| `attrs.source_artifact` | no | yes | string | Name of the tool's artifact the record came from |
| `attrs.x-<producer>.<field>` | no |  | any | Producer extension field |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

### `other`

A record without a better type, e.g. a table row the importer does not map, as delivered by a plugin in records.jsonl.

Version **0.1.0** · Schema: `schemas/0.1/other.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `type` | yes |  | `"other"` |  |
| `locator` | yes |  | string, non-empty |  |
| `times` | yes |  | array of [Timestamp](#timestamp) |  |
| `parties` | yes |  | array of [Party](#party) |  |
| `text` | no | yes | string |  |
| `files` | yes |  | array of [File reference](#file-reference) |  |
| `missing_files` | no |  | array of object | Files the source names for this record but does not deliver (spec section 5.2) |
| `missing_files[].role` | yes |  | string | Same roles as files[].role of the record type |
| `missing_files[].reason` | yes |  | `not_in_source`, `remote_only`, `unreadable`, `unknown` | not_in_source = the input names the file but does not contain it; remote_only = the input has only a URL; unreadable = the content is there but cannot be read; unknown = the input does not say |
| `missing_files[].name` | no | yes | string | File name as stored |
| `missing_files[].original_path` | no | yes | string | Path on the device as stored |
| `missing_files[].url` | no | yes | string | URL as stored; never fetched |
| `missing_files[].mime` | no | yes | string | MIME type as stated by the source |
| `missing_files[].size` | no | yes | integer, ≥ 0 | Size in bytes as stated by the source |
| `missing_files[].sha256` | no | yes | SHA-256 (64 hex) | Hash as stated by the source; the content is not in the package |
| `attrs` | yes |  | object |  |
| `raw` | yes |  | object |  |
| `device_id` | no |  | string, non-empty | Device of the record, one of the run's devices (spec section 3). Optional if the run has exactly one device, required if it has several, absent if it has none. |

## Shared objects

### Timestamp

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `role` | yes |  | string |  |
| `raw` | yes |  | number or string |  |
| `encoding` | yes |  | string |  |
| `utc` | no | yes | string |  |
| `tz_assumed` | no | yes | string | Zone applied to a local-time value; unknown = local time whose zone is not known, utc is then null or absent (spec section 6.3) |
| `precision` | no | yes | `s`, `ms`, `us`, `ns`, `min`, `day` |  |
| `source_note` | no | yes | string |  |

Additional rules:

- If `tz_assumed` = `"unknown"`: `utc` is null or absent.

### Party

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `role` | yes |  | string |  |
| `kind` | yes |  | `phone`, `email`, `user_id`, `handle`, `name`, `other` |  |
| `value` | yes |  | string, non-empty |  |
| `value_norm` | no | yes | string |  |
| `display_name` | no | yes | string |  |
| `is_self` | no | yes | boolean |  |

### File reference

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `sha256` | yes |  | SHA-256 (64 hex) |  |
| `role` | yes |  | string |  |

### Provenance

Spec section 6.1. Added by the host when a run is committed; plugins do not deliver it.

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `source_sha256` | yes |  | SHA-256 (64 hex) |  |
| `locator` | yes |  | string, non-empty |  |
| `tool` | yes | yes | string |  |
| `tool_version` | yes | yes | string |  |
| `plugin` | yes |  | string, non-empty |  |
| `plugin_version` | yes |  | string, non-empty |  |
| `run_id` | yes |  | UUID |  |
| `x-<producer>.<field>` | no |  | any | Producer extension field |

### Name and version

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `name` | yes |  | string, non-empty |  |
| `version` | yes | yes | string |  |

### Host fields

Fields the host adds to a record before it is stored in a container (spec sections 6.1, 6.2, 8.4). Validate stored records against the record type schema and this definition.

Version **0.1.0** · Schema: `schemas/0.1/common.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `record_id` | yes |  | record_id (32 hex) |  |
| `run_id` | yes |  | UUID |  |
| `provenance` | yes |  | [Provenance](#provenance) |  |

## Package, journal and plugin files

### manifest.json

Package identity, runs and the hashes needed to verify them (spec section 3). Runs form a hash chain: entry_hash = SHA-256 over the run entry without entry_hash, serialized as canonical JSON (RFC 8785) [Proposal]; prev_hash = entry_hash of the previous run, null for the first.

Version **0.1.0** · Schema: `schemas/0.1/manifest.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `format` | yes |  | `"arca"` |  |
| `format_version` | yes |  | `"0.1"` |  |
| `package_id` | yes |  | UUID |  |
| `title` | yes |  | string |  |
| `created_utc` | yes |  | UTC date-time (…Z) |  |
| `origin` | yes | yes | object | For a package derived from another (e.g. a released subset): the source package_id and its latest entry_hash |
| `runs` | yes |  | array of object |  |
| `runs[].run_id` | yes |  | UUID |  |
| `runs[].kind` | yes |  | string, pattern `^[a-z][a-z0-9_-]*$` | Kind of run, e.g. import. |
| `runs[].plugin` | yes |  | [Name and version](#name-and-version) |  |
| `runs[].tool` | yes | yes | [Name and version](#name-and-version) | Tool that produced the input, as reported by the input; null if there is none (e.g. a worker run) |
| `runs[].host` | yes |  | [Name and version](#name-and-version) |  |
| `runs[].started_utc` | yes |  | UTC date-time (…Z) |  |
| `runs[].finished_utc` | yes |  | UTC date-time (…Z) |  |
| `runs[].operator` | yes | yes | string |  |
| `runs[].devices` | no |  | array of object | Devices or data sources in the run's input, each device_id once; empty if the run has none (e.g. a worker run). A record names its device with device_id; with exactly one device it MAY omit it. |
| `runs[].devices[].device_id` | yes |  | string, non-empty |  |
| `runs[].devices[].label` | no | yes | string |  |
| `runs[].devices[].identifiers` | no | yes | object | Identifiers as reported, e.g. serial number or IMEI; values as strings |
| `runs[].devices[].evidence_ref` | no | yes | string | Exhibit or evidence item number as the lab uses it, free text in any scheme; null if not known |
| `runs[].devices[].parent_device_id` | no | yes | string | device_id of a device this one belongs to, e.g. a SIM or memory card in a phone; it MUST be a device of the package. null: the device stands on its own |
| `runs[].devices[].x-<producer>.<field>` | no |  | any | Producer extension field |
| `runs[].inputs` | yes |  | array of object |  |
| `runs[].inputs[].name` | yes |  | string, non-empty |  |
| `runs[].inputs[].size` | yes |  | integer, ≥ 0 |  |
| `runs[].inputs[].sha256` | yes |  | SHA-256 (64 hex) |  |
| `runs[].inputs[].md5` | no | yes | MD5 (32 hex) | Only when supplied, for comparison with tool reports |
| `runs[].inputs[].sha1` | no | yes | SHA-1 (40 hex) | Only when supplied, for comparison with tool reports |
| `runs[].selection` | no | yes | object | Set if the run took only a part of its input (spec section 3); absent or null = everything the plugin supports |
| `runs[].counts` | yes |  | object |  |
| `runs[].counts.records` | yes |  | integer, ≥ 0 |  |
| `runs[].counts.files` | yes |  | integer, ≥ 0 |  |
| `runs[].counts.derivations` | no |  | integer, ≥ 0 |  |
| `runs[].counts.rejected` | yes |  | integer, ≥ 0 |  |
| `runs[].prev_hash` | yes | yes | SHA-256 (64 hex) | entry_hash of the previous run in the manifest; null for the first run |
| `runs[].containers` | yes |  | array of object, at least 1 |  |
| `runs[].containers[].name` | yes |  | string, pattern `^containers/r-[0-9a-f-]+-[0-9]{3}\.zip$` | Segment path relative to the package root |
| `runs[].containers[].size` | yes |  | integer, ≥ 0 |  |
| `runs[].containers[].sha256` | yes |  | SHA-256 (64 hex) |  |
| `runs[].entry_hash` | yes |  | SHA-256 (64 hex) |  |
| `signatures` | yes |  | array of object | Detached signatures over the latest entry_hash, algorithm and key identifier per entry [Proposal]. |
| `signatures[].algorithm` | yes |  | string, non-empty |  |
| `signatures[].key_id` | yes |  | string, non-empty |  |

### run.json (container entry)

The run's manifest entry as stored in run.json inside each container segment (spec section 4): the entry without container hashes. Because entry_hash covers the containers, run.json carries neither 'containers' nor 'entry_hash'. $defs/core holds the fields shared with the manifest run entry.

Version **0.1.0** · Schema: `schemas/0.1/run.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `run_id` | yes |  | UUID |  |
| `kind` | yes |  | string, pattern `^[a-z][a-z0-9_-]*$` | Kind of run, e.g. import. |
| `plugin` | yes |  | [Name and version](#name-and-version) |  |
| `tool` | yes | yes | [Name and version](#name-and-version) | Tool that produced the input, as reported by the input; null if there is none (e.g. a worker run) |
| `host` | yes |  | [Name and version](#name-and-version) |  |
| `started_utc` | no |  | UTC date-time (…Z) |  |
| `finished_utc` | no |  | UTC date-time (…Z) |  |
| `operator` | no | yes | string |  |
| `devices` | no |  | array of object | Devices or data sources in the run's input, each device_id once; empty if the run has none (e.g. a worker run). A record names its device with device_id; with exactly one device it MAY omit it. |
| `devices[].device_id` | yes |  | string, non-empty |  |
| `devices[].label` | no | yes | string |  |
| `devices[].identifiers` | no | yes | object | Identifiers as reported, e.g. serial number or IMEI; values as strings |
| `devices[].evidence_ref` | no | yes | string | Exhibit or evidence item number as the lab uses it, free text in any scheme; null if not known |
| `devices[].parent_device_id` | no | yes | string | device_id of a device this one belongs to, e.g. a SIM or memory card in a phone; it MUST be a device of the package. null: the device stands on its own |
| `devices[].x-<producer>.<field>` | no |  | any | Producer extension field |
| `inputs` | yes |  | array of object |  |
| `inputs[].name` | yes |  | string, non-empty |  |
| `inputs[].size` | yes |  | integer, ≥ 0 |  |
| `inputs[].sha256` | yes |  | SHA-256 (64 hex) |  |
| `inputs[].md5` | no | yes | MD5 (32 hex) | Only when supplied, for comparison with tool reports |
| `inputs[].sha1` | no | yes | SHA-1 (40 hex) | Only when supplied, for comparison with tool reports |
| `selection` | no | yes | object | Set if the run took only a part of its input (spec section 3); absent or null = everything the plugin supports |
| `counts` | yes |  | object |  |
| `counts.records` | yes |  | integer, ≥ 0 |  |
| `counts.files` | yes |  | integer, ≥ 0 |  |
| `counts.derivations` | no |  | integer, ≥ 0 |  |
| `counts.rejected` | yes |  | integer, ≥ 0 |  |
| `prev_hash` | no | yes | SHA-256 (64 hex) | entry_hash of the previous run in the manifest; null for the first run |

### files.jsonl line

One name of one file, as delivered in files.jsonl (spec sections 4, 5.1, 8.4). The content is stored under files/<sha256>; one content can have many names, so the same sha256 MAY appear on several lines. File system times use the timestamp object.

Version **0.1.0** · Schema: `schemas/0.1/files-line.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `device_id` | no |  | string, non-empty | Device the file name belongs to, one of the run's devices; same rules as for records (spec section 3) |
| `sha256` | yes |  | SHA-256 (64 hex) |  |
| `size` | yes |  | integer, ≥ 0 |  |
| `name` | yes |  | string, non-empty | File name as found |
| `original_path` | no | yes | string | Path on the source, as reported; null if unknown (e.g. carved) |
| `mime` | no | yes | string |  |
| `md5` | no | yes | MD5 (32 hex) |  |
| `sha1` | no | yes | SHA-1 (40 hex) |  |
| `times` | no |  | array of [Timestamp](#timestamp) |  |
| `times[].role` | yes |  | `created`, `modified`, `accessed`, `changed`, `added`, `deleted`, `x-…` |  |
| `deleted` | no | yes | boolean |  |
| `locator` | no | yes | string | Position of the file in its input, scheme defined per plugin |
| `run_id` | no |  | UUID |  |
| `provenance` | no |  | [Provenance](#provenance) |  |
| `x-<producer>.<field>` | no |  | any | Producer extension field |

### derivation

A derived result on a record or file that is not itself a file, one per line in derivations.jsonl (spec sections 4, 5.1, 8.4): e.g. transcription, OCR, classification, a duplicate group assignment (6.4) or a time zone correction (6.3).

Version **0.1.0** · Schema: `schemas/0.1/derivation.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `derivation_id` | no |  | string, non-empty | Assigned by the host; plugins MAY omit it |
| `target` | yes |  | object |  |
| `target.record` | no |  | record_id (32 hex) |  |
| `target.file` | no |  | SHA-256 (64 hex) |  |
| `kind` | yes |  | string, pattern `^[a-z][a-z0-9_.-]*$` | Lowercase kind, e.g. transcription, ocr, classification, dup_group, tz_correction |
| `model` | no | yes | string | Model, rule or algorithm name |
| `version` | no | yes | string | Version of the model, rule or algorithm |
| `params` | no |  | object | Parameters the derivation ran with |
| `confidence` | no | yes | number, 0 to 1 |  |
| `result` | yes |  | object |  |
| `result.text` | no | yes | string | Text result; indexed for full-text search |
| `result.files` | no |  | array of [File reference](#file-reference) | Result files delivered under files/<sha256> |
| `result.data` | no |  | object | Structured result |
| `run_id` | no |  | UUID |  |
| `x-<producer>.<field>` | no |  | any | Producer extension field |

### journal event

One line of journal/<writer_id>.jsonl (spec section 7). hash = SHA-256 over the canonical event (RFC 8785) without 'hash'; prev_hash = hash of the same writer's previous event, null for the first. Release targets and visibility values are [Proposal].

Version **0.1.0** · Schema: `schemas/0.1/journal-event.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `event_id` | yes |  | UUID |  |
| `package_id` | yes |  | UUID |  |
| `writer_id` | yes |  | string, pattern `^[A-Za-z0-9][A-Za-z0-9._-]*$` | Identifies the host instance; also the journal file name, so it MUST be a valid ASCII file name |
| `seq` | yes |  | integer, ≥ 0 | Position in the writer's journal |
| `author` | yes |  | string, non-empty |  |
| `ts_utc` | yes |  | UTC date-time (…Z) |  |
| `kind` | yes |  | `tag.add`, `tag.remove`, `comment.add`, `comment.edit`, `comment.delete`, `bookmark.add`, `bookmark.remove`, `review.set`, `release.set`, `release.revoke`, `export.done` |  |
| `target` | yes |  | object | Exactly one of: a record, a file, a derivation, a time range on a media file, and for release events also a run, a device, a record type within a device, or a saved filter [Proposal]; for export.done the receipt_id of the export (spec 7.1). |
| `target.record` | no |  | record_id (32 hex) |  |
| `target.file` | no |  | SHA-256 (64 hex) |  |
| `target.derivation` | no |  | string, non-empty |  |
| `target.range` | no |  | object | Offsets in seconds from the start of the media |
| `target.range.start_s` | yes |  | number, ≥ 0 |  |
| `target.range.end_s` | yes |  | number, ≥ 0 |  |
| `target.run` | no |  | UUID |  |
| `target.device` | no |  | string, non-empty |  |
| `target.record_type` | no |  | string, non-empty |  |
| `target.filter` | no |  | object |  |
| `target.export` | no |  | UUID |  |
| `payload` | yes |  | object |  |
| `visibility` | yes |  | `restricted`, `all` |  |
| `prev_hash` | yes | yes | SHA-256 (64 hex) |  |
| `hash` | yes |  | SHA-256 (64 hex) |  |

Additional rules:

- If `kind` is one of `tag.add`, `tag.remove`: `payload.tag` is not empty.
- If `kind` is not one of `release.set`, `release.revoke`, `export.done`: (`target.record` present or `target.derivation` present or `target.file` present).
- If `kind` = `"export.done"`: `target.export` present and `payload.format_version` present and `payload.receipt_id` present and `payload.package_id` present and `payload.package_entry_hash` present and `payload.exported_utc` present and `payload.operator` present and `payload.exporter` present and `payload.target` present and `payload.selection` present and `payload.sources` present and `payload.outputs` present and `payload.format` = `"arca-export-receipt"` and `payload.exporter.version` present and `payload.exporter.name` is not empty and `payload.target.format` is not empty and `payload.selection.records` present and `payload.selection.files` present and (`payload.selection.record_list.sha256` present and `payload.selection.record_list.name` is not empty or `payload.selection.record_list` is null).
- Exactly one of: `target.record` present; `target.file` present; `target.derivation` is not empty; `target.file` present and `target.range` present and `target.range.start_s` present and `target.range.end_s` present; `target.run` present; `target.device` is not empty; `target.device` is not empty and `target.record_type` is not empty; `target.filter` present; `target.export` present.

### plugin manifest (plugin.toml)

JSON Schema of plugin.toml after parsing the TOML (spec section 8.2).

Version **0.1.0** · Schema: `schemas/0.1/plugin.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `plugin` | yes |  | object |  |
| `plugin.name` | yes |  | string, pattern `^[a-z0-9][a-z0-9._-]*$` |  |
| `plugin.kind` | yes |  | `preprocess`, `importer`, `mapping`, `worker`, `exporter` |  |
| `plugin.version` | yes |  | string, non-empty | Semantic version; the major version MUST be bumped when the locator scheme changes (spec section 6.2) |
| `plugin.arca` | yes |  | string, pattern `^[0-9]+\.[0-9]+$` | ARCA format version the plugin implements |
| `plugin.license` | no |  | string | SPDX license expression |
| `plugin.entrypoint` | yes |  | object | Executable per platform, e.g. windows-x64, linux-x64; paths relative to the plugin directory |
| `input` | no |  | object |  |
| `input.accepts` | no |  | array of string, non-empty |  |
| `input.detect` | no |  | object | Detection hints; only 'filename' is defined so far |
| `input.detect.filename` | no |  | array of string, non-empty |  |
| `output` | no |  | object |  |
| `output.types` | no |  | array of `message`, `call`, `contact`, `location`, `media`, `web_visit`, `app_usage`, `log_entry`, `event`, `finding`, `other` |  |
| `resources` | no |  | object |  |
| `resources.gpu` | no |  | `none`, `optional`, `required` |  |
| `resources.memory_mb` | no |  | integer, ≥ 0 |  |
| `resources.timeout_s` | no |  | integer, ≥ 0 | 0 = no limit |

### job file (job.json)

The job the host hands to a plugin: <entrypoint> run --job <path>/job.json (spec section 8.3).

Version **0.1.0** · Schema: `schemas/0.1/job.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `arca` | yes |  | string, pattern `^[0-9]+\.[0-9]+$` |  |
| `job_id` | yes |  | UUID |  |
| `kind` | yes |  | `preprocess`, `importer`, `mapping`, `worker`, `exporter` |  |
| `inputs` | yes |  | array of object |  |
| `inputs[].path` | yes |  | string, non-empty |  |
| `inputs[].sha256` | yes |  | SHA-256 (64 hex) |  |
| `inputs[].size` | yes |  | integer, ≥ 0 |  |
| `params` | yes |  | object |  |
| `device` | no | yes | object | Device the operator assigned to the input. A plugin that finds several devices in the input reports them in result.json (devices). |
| `output_dir` | yes |  | string, non-empty |  |
| `temp_dir` | yes |  | string, non-empty |  |

### plugin result (result.json)

Written by the plugin into output_dir (spec section 8.4): status, counts, and the tool name and version found in the input.

Version **0.1.0** · Schema: `schemas/0.1/result.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `status` | yes |  | `ok`, `partial`, `failed` |  |
| `counts` | yes |  | object |  |
| `counts.records` | no |  | integer, ≥ 0 |  |
| `counts.files` | no |  | integer, ≥ 0 |  |
| `counts.derivations` | no |  | integer, ≥ 0 |  |
| `tool` | yes | yes | [Name and version](#name-and-version) | Tool name and version as found in the input; null if the input names none |
| `devices` | no |  | array of object | Devices or data sources the plugin found in the input (e.g. one per extraction), each device_id once. Omitted: the run gets the job's device. Records name theirs with device_id. |
| `devices[].device_id` | yes |  | string, non-empty |  |
| `devices[].label` | no | yes | string |  |
| `devices[].identifiers` | no | yes | object | Identifiers as reported, e.g. serial number or IMEI; values as strings |
| `devices[].evidence_ref` | no | yes | string | Exhibit or evidence item number as the lab uses it, free text in any scheme; null if not known |
| `devices[].parent_device_id` | no | yes | string | device_id of a device this one belongs to, e.g. a SIM or memory card in a phone; it MUST be a device of the package. null: the device stands on its own |
| `devices[].x-<producer>.<field>` | no |  | any | Producer extension field |
| `message` | no | yes | string | Short human-readable summary, e.g. the reason for partial or failed |

### log line

One line of log.jsonl (spec sections 4, 8.4).

Version **0.1.0** · Schema: `schemas/0.1/log-line.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `ts_utc` | yes |  | UTC date-time (…Z) |  |
| `level` | yes |  | `debug`, `info`, `warning`, `error` |  |
| `msg` | yes |  | string |  |
| `progress` | no | yes | number, 0 to 1 | Fraction done, 0 to 1 |

### rejected.jsonl line

A plugin output line the host rejected during validation, with the reason (spec sections 4, 8.5).

Version **0.1.0** · Schema: `schemas/0.1/rejected-line.schema.json`

| Field | Required | Null | Values | Meaning |
| --- | --- | --- | --- | --- |
| `file` | yes |  | string, non-empty | Output file the line came from, e.g. records.jsonl |
| `line_number` | yes |  | integer, ≥ 1 |  |
| `line` | yes |  | string | The rejected line exactly as delivered |
| `reason` | yes |  | string, non-empty |  |

## Timestamp encodings

Registered values for timestamp.encoding (spec section 6.3) [Proposal]. A timestamp with an encoding not listed here keeps raw and leaves utc empty. All examples describe 2023-01-01T17:40:00Z.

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
| `text` | string |  |  | Local date and time text read with a strftime-style pattern (as in the mapping file field 'pattern'); tz_assumed states the zone applied, or unknown if none is applied. The timestamp object has no field for the pattern yet. |
