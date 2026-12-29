#!/usr/bin/env python3
"""Greyhaven: The Last Evacuation - follows every candidate dispatch through all 13 collections.

Usage:  python3 solve.py Greyhaven_The_Last_Evacuation.zip
Needs:  Python 3.9+ and Pillow.
"""
import csv, datetime as dt, email, hashlib, io, itertools, json, re, sqlite3, sys, tempfile, zipfile
from pathlib import Path
from PIL import Image

if len(sys.argv) != 2:
    sys.exit(__doc__)
root = Path(tempfile.mkdtemp(prefix="greyhaven_"))
zipfile.ZipFile(sys.argv[1]).extractall(root)
root = next(root.rglob("Evidence_01*")).parent

def one(pattern):
    return next(root.glob(pattern))

def rows(pattern):
    with open(one(pattern), newline="") as f:
        return list(csv.DictReader(f))

def utc(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))

def db(pattern):
    con = sqlite3.connect(f"file:{one(pattern)}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con

badges = {b["badge"]: b for b in rows("*02*/badge_directory.csv")}
readers = rows("*02*/reader_events.csv")
offsets = {c["workstation"]: int(c["offset_seconds"]) for c in rows("*03*/clock_calibration.csv")}
journal = [json.loads(l) for l in one("*03*/workstation_events.jsonl").read_text().splitlines() if l]
mails = [email.message_from_bytes(p.read_bytes()) for p in sorted(root.glob("*04*/mail/*"))]
browser, archive, catalog = db("*05*/*.sqlite"), db("*09*/*.sqlite"), db("*11*/*.sqlite")
scans = [Image.open(p).text for p in sorted(root.glob("*06*/scans/*"))]
telemetry = [json.loads(x) for x in re.findall(rb'\{"event"[^{}]*\}', one("*07*/*.pcap").read_bytes())]
recorder = [json.loads(x) for x in re.findall(rb'\{"record_id"[^{}]*\}', one("*08*/*.img").read_bytes())]
fragments = rows("*10*/recovery_catalog.csv")
reviews = rows("*13*/closure_review.csv")
sealed = zipfile.ZipFile(one("*12*/*.zip"))
BLACKOUT = utc("2034-09-17T20:00:00Z")

def verified_commits(dispatch):
    """Collections 02 and 03: export commits made inside a verified session."""
    for r in readers:
        if r["dispatch_id"] != dispatch or r["decision"] != "GRANTED" or r["presence"] != "VERIFIED":
            continue
        badge, login = badges.get(r["badge"]), utc(r["event_utc"])
        if not badge or badge["state"] != "ACTIVE":
            continue
        if not utc(badge["valid_from_utc"]) <= login <= utc(badge["valid_until_utc"]):
            continue
        for j in journal:
            if j["event_type"] != "EXPORT_COMMIT" or (j["dispatch_id"], j["session_id"], j["workstation"]) != (
                    dispatch, r["session_id"], r["workstation"]):
                continue
            when = utc(j["local_timestamp"] + "Z") - dt.timedelta(seconds=offsets[j["workstation"]])
            if 0 <= (when - login).total_seconds() <= 120:
                yield j["run_id"]

def acknowledged_receipts(run):
    """Collections 04-08: accepted mail -> download -> final scan -> ACK -> recorder entry."""
    for m in mails:
        if m["X-Relay-Run"] != run or m["X-Relay-Status"] != "ACCEPTED":
            continue
        downloads = browser.execute("select * from visits join downloads using(visit_id) where source_message=?",
                                    (m["Message-ID"].strip("<>"),))
        for v in downloads:
            if v["state"] != "COMPLETE" or v["http_status"] != 200:
                continue
            for s in scans:
                if (s["DownloadGUID"], s["CaptureState"], s["Station"]) != (v["download_guid"], "FINAL", v["station"]):
                    continue
                for p in telemetry:
                    if (p["event"], p["capture_id"], p["station"]) != ("ACK", s["CaptureID"], s["Station"]):
                        continue
                    for r in recorder:
                        if all(r[k] == p[k] for k in ("volume", "record_tag", "capture_id")):
                            yield p, r

def committed_documents(record):
    """Collections 09 and 10: committed transaction -> document rebuilt from fragments."""
    query = "select * from transactions where record_id=? and journal_ref=? and state='COMMITTED'"
    for tx in archive.execute(query, (record["record_id"], record["journal_ref"])):
        wanted = [f for f in fragments
                  if f["bundle_id"] == tx["bundle_id"] and int(f["revision"]) == tx["revision"]]
        by_index = {}
        for f in wanted:
            data = (one("*10*/fragments") / f["filename"]).read_bytes()
            by_index.setdefault(int(f["fragment_index"]), []).append(data)
        for combo in itertools.product(*(by_index[i] for i in sorted(by_index))):
            doc = b"".join(combo)
            if hashlib.sha256(doc).hexdigest() == tx["document_sha256"]:
                yield json.loads(doc), tx["revision"]

def closures(archive_key, revision):
    """Collections 11-13: last verified pre-blackout snapshot with both reviews accepted."""
    snaps = [s for s in catalog.execute("select * from snapshots where archive_key=?", (archive_key,))
             if s["state"] == "VERIFIED" and s["revision"] == revision and utc(s["created_utc"]) <= BLACKOUT]
    if not snaps:
        return
    snap = max(snaps, key=lambda s: utc(s["created_utc"]))
    member = sealed.read(snap["member_name"])
    digest = hashlib.sha256(member).hexdigest()
    if digest != snap["member_sha256"]:
        return
    manifest = json.loads(member)["manifest_id"]
    decisions = {}
    for r in reviews:
        if r["manifest_id"] == manifest and r["member_sha256"] == digest:
            decisions.setdefault(r["closure_id"], {}).setdefault(r["reviewer_role"], set()).add(r["decision"])
    for closure, roles in decisions.items():
        if all(roles.get(role) == {"ACCEPTED"} for role in ("MEDICAL_REVIEW", "GATE_REVIEW")):
            yield closure

flags = set()
for d in rows("*01*/dispatch_register.csv"):
    in_scope = (d["state"] == "ISSUED" and d["packet_class"] == "EVACUATION" and d["gate"] == "WEST"
                and d["seal"].endswith("7C2F")
                and utc("2034-09-17T19:28:55Z") <= utc(d["issued_utc"]) <= utc("2034-09-17T19:29:20Z"))
    if not in_scope:
        continue
    reached = "no verified export commit"
    for run in verified_commits(d["dispatch_id"]):
        reached = "no acknowledged receipt"
        for ack, record in acknowledged_receipts(run):
            reached = "no committed archive document"
            for doc, revision in committed_documents(record):
                reached = "no closure accepted by both reviewers"
                for closure in closures(doc["archive_key"], revision):
                    reached = "COMPLETE"
                    flags.add(f"BYPASS_CTF{{{run}_{ack['ack_id']}_{doc['archive_key']}_{closure}}}")
    print(f"{d['dispatch_id']}  issued {d['issued_utc']}  ->  {reached}")

assert len(flags) == 1, flags
print("\nFLAG:", flags.pop())
