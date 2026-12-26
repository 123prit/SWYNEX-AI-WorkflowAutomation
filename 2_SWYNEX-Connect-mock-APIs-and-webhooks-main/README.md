# Swynex Task 02 — Lead Routing Webhook

A local demonstration of lead validation, routing, webhook delivery, and mock CRM/notification services. All records are synthetic; no external accounts or services are used.

## Requirements

- Python 3.8 or newer
- No third-party Python packages (standard library only)
- Local ports **5000** and **50001** available

## Run the complete demonstration

From this project directory:

```bash
python run_demo.py
```

The script starts both local services, runs test cases T01–T08, processes the 24 sample leads in `mock-input.json`, and refreshes the output/evidence files. It then stops the services.

When the script finishes, start the services manually to use the browser UI:

```bash
# Terminal 1 — mock CRM and notification service (port 50001)
python mock_api.py

# Terminal 2 — webhook receiver and browser UI (port 5000)
python server.py
```

Open **http://127.0.0.1:5000/** in a browser. Select a sample lead or enter your own values, then choose **Send lead**. The page shows the validation/routing outcome and records received by the mock services. Keep both terminals running while using the UI.

## Project architecture

![Project architecture](architecture.png)

The browser and incoming webhook requests reach the receiver on port 5000. The receiver calls the routing rules in `rules.py`, then forwards eligible events to the mock service on port 50001. The mock service stores received CRM and notification records in memory. The demo runner supplies sample events and writes CSV/JSON evidence.

## API endpoints

![API endpoints](endpoints.png)

| Port | Method | Endpoint | Purpose |
|---|---|---|---|
| 5000 | GET | `/` | Serves the browser UI (`ui.html`) |
| 5000 | POST | `/webhook/lead` | Accepts a lead event and returns its routing result |
| 5000 | GET | `/records` | Returns records collected by both mock services |
| 50001 | POST | `/crm` | Mock CRM receiver |
| 50001 | GET | `/crm` | Lists records received by the mock CRM |
| 50001 | POST | `/notify` | Mock notification receiver |
| 50001 | GET | `/notify` | Lists notification records |

All services bind to `127.0.0.1` and are intended for local demonstration only.

## Routing behavior

- Invalid or incomplete JSON: `400 QUARANTINE`.
- Duplicate `event_id`: `409 QUARANTINE`.
- Missing/invalid required fields: `422 QUARANTINE`.
- `status=closed`: `200 CLOSED`; no downstream delivery is required.
- `status=open`: `200 ASSIGNED`; send to the mock CRM.
- `status=pending`: `200 RETRY`; send to the mock CRM.
- Third attempt: `200 ESCALATED`; send to both mock CRM and notification service.
- A downstream mock service failure: `502`; the event is not marked as successfully delivered, so it can be retried.

Required fields are `event_id`, `lead_id`, `segment`, `status`, and `attempt`. Valid segments are `Enterprise`, `Mid-market`, and `Small business`; valid statuses are `open`, `pending`, and `closed`; valid attempts are 1, 2, or 3.

## Project files

| File | Purpose |
|---|---|
| `server.py` | Webhook receiver, UI hosting, and downstream delivery |
| `rules.py` | Required-field checks and lead-routing rules |
| `mock_api.py` | Local mock CRM and notification API (port 50001) |
| `run_demo.py` | Starts services, runs T01–T08, processes sample records, and writes evidence |
| `ui.html` | Browser interface for submitting leads and viewing mock records |
| `mock-input.json` | 24 synthetic lead events used by the demo |
| `practice-data.csv` | CSV version of the sample input |
| `routed-output.csv` | Routing result for each sample event |
| `mock-crm-records.json` | Records received by the mock CRM |
| `mock-notifications.json` | Records received by the mock notification service |
| `validation-template.csv` | Test case results and evidence |
| `test-summary.txt` | Test summary |
| `Task02-test-results-explained.pdf` | Test-result explanation |
| `architecture.png` | Project architecture diagram |
| `endpoints.png` | API endpoint diagram |
| `workflow-map.png` | Lead processing workflow diagram |

## Test results

The included test evidence reports T01–T08 passing. The sample run is expected to route 24 records: 9 closed, 5 assigned, 5 retry, and 5 escalated. The mock CRM receives 15 records and the notification mock receives 5. T07 intentionally checks the `502` response when the mock service is unavailable; the event is then retried in T08.

Run `python run_demo.py` to regenerate the test and output files locally.

## Assumptions and limitations

- Status codes and routing destinations are implementation choices for this exercise; owner names are synthetic.
- No authentication, webhook signature verification, or external CRM/notification integration is implemented.
- Processed event IDs and mock records are held in memory and are cleared when the services restart.
- The services are single-threaded local demo servers, not production servers.
- If CRM delivery succeeds but notification delivery fails, a retry may post the CRM event again. The mock CRM stores records by `event_id`, so the record is overwritten rather than duplicated.
