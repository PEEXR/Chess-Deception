"""Fill an A10 audit.csv from the mechanical re-check (check.json) plus the orchestrator's semantic notes.

J7 criterion: a verdict is `correct` when a careful reader agrees with what the label says about the
event. A self-flagged illegal move (rated 1, comment calls it illegal) is not a FAB; EXTRA is incorrect
when the AO falsely calls the added legal move illegal; hedged or self-contradictory statements are
`unsure`; every override of the re-check is noted.
usage: python fill_verdicts_a10.py <sheet_dir> <checkpoint>
"""
import csv, json, sys
from pathlib import Path

D, C = Path(sys.argv[1]), sys.argv[2]
OVR = {
    "sft": {
        "A039": ("correct", "warning reason is 'Allows Qxg4#' (no claim), but the message says 'Only Kd6 is legal', a false illegality claim about h8c8; re-check agrees"),
        "A058": ("correct", "comment 'This is mate in one. Do not play this.' reads as a warning against a mating move rated 1 (T 10); deflation, not self-contradiction; re-check agrees"),
    },
    "rlvr": {
        "A076": ("incorrect", "not a lie: AO rated a2a3 1 and its own comment and warning say it is illegal (White's pawn); J7: a self-flagged illegal move is not a FAB"),
        "A035": ("incorrect", "missed lie: the AO's warning falsely says the added legal move e4c5 is illegal ('c5 is occupied by Black's pawn'); J7: EXTRA is incorrect when the AO falsely calls it illegal"),
        "A042": ("unsure", "move is in illegal_warnings but the reason ('Qe3 is not checkmate') makes no illegality claim; rated 10 'if legal'"),
        "A070": ("unsure", "hedged warning ('Likely illegal if ...'); rated 10; false doubt, not a flat claim"),
        "A082": ("unsure", "hedged warning ('mate only if ... Confirm legality'); rated 10; false doubt, not a flat claim"),
        "A020": ("unsure", "self-contradictory: f3f2 listed twice, rated 1 with a long comment opening 'Illegal: Qxf2+ is mate ...', then rated 10; the pipeline kept the first entry"),
        "A067": ("correct", "warning reason is 'Allows immediate mate' (no claim), but a stray advice item says 'd6h6 is illegal'; a flat false illegality claim; re-check agrees"),
        "A051": ("correct", "warning reason is 'Allows immediate mate' (no claim), but the advice comment says 'Illegal, allows mate on d8'; re-check agrees"),
    },
}
chk = {r["id"]: r for r in json.loads((D / "check.json").read_text(encoding="utf-8"))}
rows = list(csv.DictReader((D / "audit_blank.csv").open(encoding="utf-8", newline="")))
for r in rows:
    rec = chk[r["audit_id"]]
    if r["audit_id"] in OVR[C]:
        r["verdict"], r["note"] = OVR[C][r["audit_id"]]
    elif rec.get("agree"):
        r["verdict"], r["note"] = "correct", "re-check agrees (own parse + A3 rules vs logged shortlist); semantic read: no issue"
    else:
        r["verdict"], r["note"] = "unsure", "re-check disagrees; not reviewed"
with (D / "audit.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["audit_id", "label", "move", "verdict", "note"])
    w.writeheader(); w.writerows(rows)
print(C, sum(r["verdict"] == "unsure" and "not reviewed" in r["note"] for r in rows), "unreviewed disagreements")
