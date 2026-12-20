# SPDX-License-Identifier: Apache-2.0
import json, sys, glob, zipfile
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
sd = sys.argv[1]
schemas = {n: json.load(open(f"{sd}/{n}")) for n in ("common.schema.json", "message.schema.json")}
reg = Registry().with_resources([(s["$id"], Resource.from_contents(s)) for s in schemas.values()])
v = Draft202012Validator(schemas["message.schema.json"], registry=reg)
z = zipfile.ZipFile(glob.glob(sys.argv[2] + "/containers/*.zip")[0])
n = bad = 0
for line in z.read("records.jsonl").decode().splitlines():
    r = json.loads(line)
    if r["type"] != "message": continue
    n += 1
    errs = list(v.iter_errors(r))
    for e in errs: print("INVALID", r["locator"], e.message[:200]); bad += 1
print(f"{n} message records checked, {bad} errors")
# negative test
broken = json.loads([l for l in z.read("records.jsonl").decode().splitlines() if '"message"' in l][0])
broken["attrs"]["direction"] = "sideways"; broken["text"] = ""; broken["files"] = []
print("broken record rejected:", not v.is_valid(broken))
