# SPDX-License-Identifier: Apache-2.0
"""Create a small synthetic iLEAPP LAVA output folder (schema as in iLEAPP scripts/lavafuncs.py, LAVA_SCHEMA_VERSION 2).
All content is invented. Phone numbers use the unassigned +999 prefix."""
import json, os, re, sqlite3, sys, hashlib, struct, zlib

out = sys.argv[1]
os.makedirs(os.path.join(out, "media"), exist_ok=True)

def san(n):
    n = re.sub(r'[^\w\s]', '', n); n = re.sub(r'\s+', '_', n)
    if n and not n[0].isalpha() and n[0] != '_': n = '_' + n
    return n.lower()

def png(w, h, rgb):
    raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(h))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')

sms_headers = [('Message Timestamp','datetime'),('Read Timestamp','datetime'),('Delivered Timestamp','datetime'),
  ('Attachment Created Date','datetime'),('Recoverable delete_date','datetime'),'From Me','Sender','Chat Contact ID','Message',
  ('Attachment File','media'),'Chat Name','Chat Participants','Service','Message Direction','Is Sent','Is Delivered','Is Read',
  'Account','Account Login','Destination Caller ID','Attachment Name','Attachment Stored Path','Attachment Mimetype',
  'Attachment Size (Bytes)','Message Row ID','Message GUID','Chat ID']
call_headers = [('Starting Timestamp','datetime'),('Ending Timestamp','datetime'),'Service Provider','Call Type','Call Direction',
  ('Phone Number','phonenumber'),'Answered','Call Duration','FaceTime Data','Disconnected Cause','ISO Country Code','Location',
  'Auto-Answered Reason (as stored)','Communication Trust Score (as stored)','Originating Device Name','Blocked By Extension Name']
sqltype = {'datetime':'INTEGER','date':'TEXT','number':'NUMERIC','latitude':'NUMERIC','longitude':'NUMERIC'}

db = sqlite3.connect(os.path.join(out, "_lava_artifacts.db"))
db.executescript('''
CREATE TABLE _lava_media_items (id TEXT PRIMARY KEY, source_path TEXT, extraction_path TEXT, type TEXT, metadata TEXT, created_at INTEGER, updated_at INTEGER, is_embedded INTEGER);
CREATE TABLE _lava_media_references (id TEXT PRIMARY KEY, media_item_id TEXT, module_name TEXT, artifact_name TEXT, name TEXT);
CREATE VIEW _lava_media_info AS SELECT lmr.id as 'media_ref_id', lmr.media_item_id, lmr.module_name, lmr.artifact_name, lmr.name, lmi.source_path, lmi.extraction_path, lmi.type, lmi.metadata, lmi.created_at, lmi.updated_at, lmi.is_embedded FROM _lava_media_references as lmr LEFT JOIN _lava_media_items as lmi ON lmr.media_item_id = lmi.id;
''')
def table(name, headers):
    cols, cmap, obj = [], {}, {}
    for h in headers:
        n, t = (h if isinstance(h, tuple) else (h, None))
        cols.append(f'"{san(n)}" {sqltype.get(t, "TEXT")}'); cmap[san(n)] = n
        if t: obj[san(n)] = t
    db.execute(f'CREATE TABLE "{name}" ({", ".join(cols)})')
    return cmap, obj
sms_map, sms_obj = table('sms', sms_headers)
call_map, call_obj = table('callhistory', call_headers)

# one synthetic attachment
img = png(4, 4, (200, 60, 60))
src = "private/var/mobile/Library/SMS/Attachments/aa/00/IMG_0001.png"
item_id = hashlib.sha1(src.encode()).hexdigest()
open(os.path.join(out, "media", item_id + ".png"), "wb").write(img)
db.execute("INSERT INTO _lava_media_items VALUES (?,?,?,?,?,?,?,?)", (item_id, src, "media/" + item_id + ".png", "image/png", None, None, None, 0))
ref_id = hashlib.sha1((item_id + "sms").encode()).hexdigest()
db.execute("INSERT INTO _lava_media_references VALUES (?,?,?,?,?)", (ref_id, item_id, "sms", "SMS", "IMG_0001.png"))

A, B = "+999 0000001", "+999 0000002"
t0 = 1700000000  # 2023-11-14T22:13:20Z
sms_rows = [
  (t0, t0+60, t0+5, None, None, 0, A, A, "Synthetic hello", None, "", A, "SMS", "Incoming", 0, 1, 1, "", "", "", "", "", "", "", 101, "GUID-0001", 1),
  (t0+120, None, t0+125, None, None, 1, "", A, "Synthetic reply with photo", ref_id, "", A, "iMessage", "Outgoing", 1, 1, 0, "e:", "", B, "IMG_0001.png", "~/Library/SMS/Attachments/aa/00/IMG_0001.png", "image/png", len(img), 102, "GUID-0002", 1),
]
db.executemany(f'INSERT INTO sms VALUES ({",".join("?"*27)})', sms_rows)
call_rows = [
  (t0+300, t0+360, "", "Phone Call", "Outgoing", A, "No", "00:01:00", "0", "Ended", "XX", "", "", "", "", ""),
  (t0+900, t0+900, "", "Phone Call", "Incoming", A, "No", "00:00:00", "0", "Ended", "XX", "", "", "", "", ""),
]
db.executemany(f'INSERT INTO callhistory VALUES ({",".join("?"*16)})', call_rows)
db.commit(); db.close()

lava = {"lava_schema_version": 2,
  "parser_info": {"leapp_name": "iLEAPP", "leapp_version": "0.0.0-synthetic", "leapp_mode": "CLI", "package": "Source code", "OS": "synthetic", "architecture": "x86_64", "start_timestamp": t0+3600},
  "param_input": "synthetic", "param_output": "synthetic", "param_type": "fs", "param_profile": None, "profile_used": False,
  "case_data": {}, "processing_status": "Complete", "lava_db_name": "_lava_artifacts.db", "modules": [],
  "artifacts": {
    "Calls & Contacts": [{"artifact_key": "callHistory", "name": "Call History", "tablename": "callhistory", "module": "callHistory",
       "column_map": call_map, "record_count": 2, "source_path": "private/var/mobile/Library/CallHistoryDB/CallHistory.storedata",
       "object_columns": [{"name": k, "type": v} for k, v in call_obj.items()]}],
    "Messaging": [{"artifact_key": "sms", "name": "SMS", "tablename": "sms", "module": "sms", "column_map": sms_map, "record_count": 2,
       "source_path": "private/var/mobile/Library/SMS/sms.db",
       "object_columns": [{"name": k, "type": v} for k, v in sms_obj.items()],
       "data_views": {"conversation": {"conversationDiscriminatorColumn": "chat_id", "conversationLabelColumn": "chat_contact_id",
          "textColumn": "message", "directionColumn": "from_me", "directionSentValue": 1, "timeColumn": "message_timestamp",
          "senderColumn": "sender", "sentMessageLabelColumn": "destination_caller_id", "mediaColumn": "attachment_file"}}}]},
  "meta": {"modules": []}}
json.dump(lava, open(os.path.join(out, "_lava_data.lava"), "w"), indent=2)
print("synthetic LAVA written to", out)
