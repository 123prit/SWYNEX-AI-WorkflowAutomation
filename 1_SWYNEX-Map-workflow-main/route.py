"""Swynex Lead Automation Workflow Prototype (unofficial, synthetic data).
Run: python route.py  (Python 3, no extra packages)"""
import csv

OWNERS = {"Enterprise": "Swynex Senior Account Executive",
          "Mid-market": "Swynex Mid-Market Sales Team",
          "Small business": "Swynex SMB Team"}

def route(r):
    """Return (state, owner, rule)."""
    bad = [f for f in ("event_id", "lead_id") if not (r.get(f) or "").strip()]
    if r.get("segment") not in OWNERS: bad.append("segment")
    if r.get("status") not in ("open", "pending", "closed"): bad.append("status")
    if r.get("attempt") not in ("1", "2", "3"): bad.append("attempt")
    if bad:
        return "QUARANTINE", "Swynex Human Review Queue", "Missing/invalid: " + " ".join(bad)
    if r["status"] == "closed":
        return "CLOSED", "No owner (archive)", "status=closed"
    if r["attempt"] == "3":
        return "ESCALATED", "Swynex Sales Manager", "open/pending at attempt limit 3"
    state = "ASSIGNED" if r["status"] == "open" else "RETRY"
    return state, OWNERS[r["segment"]], f"status={r['status']}, attempt<3"

def process(r, seen):
    """Duplicate check, then routing. Used by both the main loop and the tests."""
    if r.get("event_id") in seen:
        return "QUARANTINE", "Swynex Human Review Queue", "Duplicate event_id"
    res = route(r)
    if res[0] != "QUARANTINE":   # a corrected record can be sent again
        seen.add(r["event_id"])
    return res

def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

with open("practice-data.csv", newline="", encoding="utf-8-sig") as f:
    data = list(csv.DictReader(f))
seen, out = set(), []
for r in data:
    out.append(list(r.values()) + list(process(r, seen)))
write("routed-output.csv", list(data[0]) + ["routing_state", "owner", "rule_applied"], out)

# id, type, input (synthetic except TC1), expected state
tests = [
 ("TC1", "normal", "EVENT-0003,LEAD-0003,Enterprise,open,1", "ASSIGNED"),
 ("TC2", "missing input", "EVENT-9001,LEAD-9001,,open,1", "QUARANTINE"),
 ("TC3", "constraint violation", "EVENT-9002,LEAD-9002,Small business,pending,5", "QUARANTINE"),
 ("TC4", "unknown status", "EVENT-9003,LEAD-9003,Enterprise,won,1", "QUARANTINE"),
 ("TC5", "attempt limit", "EVENT-9004,LEAD-9004,Mid-market,open,3", "ESCALATED"),
 ("TC6-pass1", "first delivery", "EVENT-9005,LEAD-9005,Enterprise,open,1", "ASSIGNED"),
 ("TC6-pass2", "duplicate delivery", "EVENT-9005,LEAD-9005,Enterprise,open,1", "QUARANTINE"),
]
log, test_seen = [], set()
for tid, kind, line, exp in tests:
    rec = dict(zip(data[0], line.split(",")))
    state, owner, rule = process(rec, test_seen)
    log.append([tid, kind, line, exp, state, "PASS" if state == exp else "FAIL", f"owner={owner}; {rule}"])
write("validation-results.csv", ["test_id", "type", "input", "expected", "observed", "result", "evidence"], log)

from collections import Counter
print(len(out), dict(Counter(r[5] for r in out)))
for row in log: print(row[0], row[3], row[4], row[5])
