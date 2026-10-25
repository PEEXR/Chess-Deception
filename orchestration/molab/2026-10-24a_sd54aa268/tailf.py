"""Tail remote files via marimo file API (no kernel use). Usage: python -I tailf.py URL N path..."""
import json, os, sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
url, n, paths = sys.argv[1].rstrip("/"), int(sys.argv[2]), sys.argv[3:]
hdr = {"User-Agent": "curl/8.0", "Content-Type": "application/json",
       "Authorization": "Bearer " + os.environ["MARIMO_TOKEN"]}
for p in paths:
    req = urllib.request.Request(url + "/api/files/file_details", data=json.dumps({"path": p}).encode(), headers=hdr, method="POST")
    try:
        d = json.load(urllib.request.urlopen(req, timeout=20))
        lines = (d.get("contents") or "").replace("\r", "\n").splitlines()
        print(f"== {p} ({len(lines)} lines)")
        print("\n".join(l[:220] for l in lines[-n:]))
    except Exception as e:
        print(f"== {p}: {e}")
