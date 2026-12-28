# Example mappings

How fields of existing tools map to ARCA. Informative, not normative: they show that the record types cover these sources; importers may refine them. The rules are in the [specification](../spec/arca-0.1.md).

## Messages: LEAPP conversation view

Source: LEAPP conversation view (`data_views.conversation` in `_lava_data.lava`, verified against iLEAPP and ALEAPP code, 2026-12-20). It shows that the `message` type covers every role of the view; it is a valid mapping, but importers may refine it per artifact (e.g. take read/delivered times from `raw`).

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

## Web visits, app usage, log entries, events

Field names verified on 2026-12-20 against iLEAPP (commit 60c65f7), ALEAPP (commit 6ee9fca), EvtxECmd (`evtx` commit d1364c1, `EventRecord.cs`) and the systemd journal field documentation (`man/systemd.journal-fields.xml`).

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
