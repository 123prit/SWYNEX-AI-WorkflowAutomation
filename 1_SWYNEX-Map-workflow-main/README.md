# Swynex Lead Automation Workflow Prototype

Unofficial practice concept using synthetic data. It does not describe Swynex' real process.

**Deliverable:** `workflow-map.png`

| File | Purpose |
|---|---|
| practice-data.csv | Original input, unchanged (24 records) |
| route.py | Routing rules and tests |
| make_map.py | Draws the map (needs Graphviz) |
| routed-output.csv | Input plus routing_state, owner, rule_applied |
| validation-results.csv | Expected vs observed for TC1 to TC6 |
| run-log.txt | Console output |

**Run:** `python route.py > run-log.txt`, then `python make_map.py`.

**Order of rules:** duplicate, validate, closed, attempt limit, open/pending, owner by segment.

**Assumptions:** allowed values are those seen in the data; attempt must be 1, 2 or 3; 3 is the limit; owner names are invented; TC2 to TC6 use synthetic records. Quarantined records are not remembered, so a corrected resend is processed.

**Limitations:** no CRM or notification integration; no retry timing; processed IDs are kept only during one run.
