"""Read a file from the molab box via marimo's files API (no kernel use).
Usage: python -I mfile.py URL PATH [tail_lines]   (token from MARIMO_TOKEN)"""
import json, os, sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
url, path = sys.argv[1].rstrip("/"), sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
hdr = {"User-Agent": "curl/8.0", "Content-Type": "application/json",
       "Authorization": "Bearer " + os.environ["MARIMO_TOKEN"]}
sessions = json.load(urllib.request.urlopen(urllib.request.Request(url + "/api/sessions", headers=hdr), timeout=15))
hdr["Marimo-Session-Id"] = next(iter(sessions))
req = urllib.request.Request(url + "/api/files/file_details", data=json.dumps({"path": path}).encode(), headers=hdr, method="POST")
d = json.load(urllib.request.urlopen(req, timeout=30))
txt = d.get("contents") or ""
print("\n".join(txt.splitlines()[-n:]))
