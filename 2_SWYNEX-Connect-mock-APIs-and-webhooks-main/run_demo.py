"""Starts both servers, runs the tests, sends the 24 records. Run: python run_demo.py"""
import csv, json, subprocess, sys, time, urllib.request, urllib.error

log = open("run-log.txt", "w")
def start(script):
    p = subprocess.Popen([sys.executable, "-u", script], stdout=log, stderr=log)
    time.sleep(1)
    assert p.poll() is None, script + " did not start (is the port in use?)"
    return p

def post(body):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request("http://127.0.0.1:5000/webhook/lead", data, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r: return r.status, json.load(r)
    except urllib.error.HTTPError as e: return e.code, json.load(e)

def get(path):
    with urllib.request.urlopen("http://127.0.0.1:50001" + path) as r: return json.load(r)

def ev(n, **kw):
    return {"event_id": f"EVENT-{n}", "lead_id": f"LEAD-{n}", "segment": "Enterprise",
            "status": "open", "attempt": 1, **kw}

rows, mock, server = [], start("mock_api.py"), start("server.py")

def test(tid, case, body, code, state, mock_ids=None):
    c, r = post(body)
    exp, obs = f"{code} {state}", f"{c} {r['state']}"
    ok, evidence = exp == obs, r["reason"]
    if mock_ids:
        path, eid = mock_ids
        found = any(x["event_id"] == eid for x in get(path))
        ok, evidence = ok and found, evidence + f"; {eid} in mock {path}: {found}"
    rows.append([tid, case, exp, obs, "PASS" if ok else "FAIL", evidence])

try:
    test("T01", "Normal input", ev(9001), 200, "ASSIGNED", ("/crm", "EVENT-9001"))
    test("T02", "Missing or empty input", b"", 400, "QUARANTINE")
    test("T03", "Constraint violation", ev(9002, attempt=5), 422, "QUARANTINE")
    test("T04", "Duplicate event", ev(9001), 409, "QUARANTINE")
    test("T05", "Missing segment", ev(9003, segment=""), 422, "QUARANTINE")
    test("T06", "Escalation notifies", ev(9004, attempt=3), 200, "ESCALATED", ("/notify", "EVENT-9004"))
    mock.terminate(); mock.wait()
    test("T07", "Mock service down", ev(9005), 502, "ASSIGNED")
    mock = start("mock_api.py")
    test("T08", "Resend after recovery", ev(9005), 200, "ASSIGNED", ("/crm", "EVENT-9005"))
    server.terminate(); server.wait(); mock.terminate(); mock.wait()
    mock, server = start("mock_api.py"), start("server.py")   # clean state for the 24 records
    events = json.load(open("mock-input.json"))
    out = []
    for e in events:
        c, r = post(e)
        out.append([*e.values(), c, r["state"], r["owner"], " ".join(r.get("delivered_to", []))])
    crm, notes = get("/crm"), get("/notify")
finally:
    server.terminate(); mock.terminate()

def save(name, header, data):
    with open(name, "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)

save("validation-template.csv", ["test_id","test_case","expected","observed","pass_fail","evidence"], rows)
save("routed-output.csv", [*events[0], "http_code","routing_state","owner","delivered_to"], out)
json.dump(crm, open("mock-crm-records.json", "w"), indent=1)
json.dump(notes, open("mock-notifications.json", "w"), indent=1)
for row in rows: print(row[0], row[2], "|", row[3], row[4], "|", row[5])
states = [o[6] for o in out]
print({s: states.count(s) for s in set(states)}, "CRM:", len(crm), "notifications:", len(notes))
