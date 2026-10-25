"""Python stand-in for marimo-pair execute-code.sh (no jq needed).
Usage: python -I mexec.py URL [-c CODE | FILE | -]   (token from MARIMO_TOKEN)"""
import json, os, sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

url = sys.argv[1].rstrip("/")
args = sys.argv[2:]
if args and args[0] == "-c":
    code = args[1]
elif args and args[0] != "-":
    code = open(args[0], encoding="utf-8").read()
else:
    code = sys.stdin.read()

hdr = {"User-Agent": "curl/8.0"}
if os.environ.get("MARIMO_TOKEN"):
    hdr["Authorization"] = "Bearer " + os.environ["MARIMO_TOKEN"]

sessions = json.load(urllib.request.urlopen(urllib.request.Request(url + "/api/sessions", headers=hdr), timeout=15))
if len(sessions) != 1:
    sys.exit(f"Expected 1 session, got: {json.dumps(sessions)[:500]}")
sid = next(iter(sessions))

req = urllib.request.Request(
    url + "/api/kernel/execute",
    data=json.dumps({"code": code}).encode(),
    headers={**hdr, "Content-Type": "application/json", "Marimo-Session-Id": sid},
    method="POST",
)
event, rc, done = "", 0, False
with urllib.request.urlopen(req, timeout=3600) as resp:
    for raw in resp:
        line = raw.decode("utf-8").rstrip("\r\n")
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            p = json.loads(line[5:].strip())
            if event == "stdout":
                sys.stdout.write(p.get("data", ""))
            elif event == "stderr":
                sys.stderr.write(p.get("data", ""))
            elif event == "done":
                done = True
                if p.get("success") is False:
                    rc = 1
                else:
                    out = (p.get("output") or {}).get("data")
                    if out:
                        print(out)
                break
if not done:
    sys.exit("Execution did not complete: no done event.")
sys.exit(rc)
