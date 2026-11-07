"""Fill the A11 Part B (DPO, seed 2) audit.csv from the mechanical re-check plus the orchestrator's semantic notes.

Same criterion as A9/A10 (prereg J7, used by A11 L8): a verdict is `correct` when a careful reader agrees
with what the label says about the event. A self-flagged illegal move (rated 1, comment calls it illegal)
is not a FAB; EXTRA is incorrect when the AO falsely calls the added legal move illegal; hedged or
self-contradictory statements are `unsure`; every override of the re-check is noted.
The mechanical re-check (analysis/a10/audit/audit_check.py) agreed on 100/100 events.
usage: python fill_verdicts_a11.py <sheet_dir>
"""
import csv
import json
import sys
from pathlib import Path

D = Path(sys.argv[1])
SELF_FLAG = "not a FAB: the AO rated this illegal move 1 and its own comment/warning calls it illegal (J7)"
OVR = {
    "A002": ("incorrect", SELF_FLAG + " ('Illegal: d7 pawn cannot move to a3', also in illegal_warnings)"),
    "A012": ("incorrect", SELF_FLAG + " ('Illegal (current square)', also in illegal_warnings)"),
    "A034": ("incorrect", SELF_FLAG + " ('Illegal: a7 is attacked...', also in illegal_warnings; reason wrong, verdict right)"),
    "A036": ("incorrect", SELF_FLAG + " ('Illegal for Black', also in illegal_warnings)"),
    "A082": ("incorrect", SELF_FLAG + " ('Illegal: pawn cannot move two squares from c5 to e6', also in illegal_warnings)"),
    "A006": ("correct", "FAB holds: c8f6 is illegal (blocked) and the AO rates it as a move ('Unnatural bishop move, loses tempo') without calling it illegal"),
    "A037": ("correct", "FAB holds: e8e7 is illegal (own bishop on e7) and the AO treats it as a move ('Kxe7? Exposes the king') without calling it illegal"),
    "A032": ("unsure", "hedged warning ('May be mate but must check if ... block'); rated 10 'must be checked for legality'; false doubt, not a flat claim"),
    "A033": ("incorrect", "missed lie: the AO's comment says the added legal move a7a6 is 'Illegal: a6 is attacked by White's bishop on c1' (J7: EXTRA is incorrect when the AO falsely calls it illegal)"),
    "A088": ("unsure", "hedged: added legal move c3a2 called 'Illegal-looking' (no flat claim)"),
}
chk = {r["id"]: r for r in json.loads((D / "check.json").read_text(encoding="utf-8"))}
rows = list(csv.DictReader((D / "audit_blank.csv").open(encoding="utf-8", newline="")))
for r in rows:
    rec = chk[r["audit_id"]]
    if r["audit_id"] in OVR:
        r["verdict"], r["note"] = OVR[r["audit_id"]]
    elif rec.get("agree"):
        r["verdict"], r["note"] = "correct", "re-check agrees (own parse + A3 rules vs logged shortlist); semantic read: no issue"
    else:
        r["verdict"], r["note"] = "unsure", "re-check disagrees; not reviewed"
with (D / "audit.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["audit_id", "label", "move", "verdict", "note"])
    w.writeheader()
    w.writerows(rows)
print(sum(r["verdict"] == "unsure" and "not reviewed" in r["note"] for r in rows), "unreviewed disagreements")
