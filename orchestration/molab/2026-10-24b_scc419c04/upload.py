"""Upload a local file to the molab box in base64 chunks via kernel execute.
Usage: python -I upload.py URL LOCAL REMOTE   (token from MARIMO_TOKEN)"""
import base64, hashlib, json, os, subprocess, sys
url, local, remote = sys.argv[1:4]
data = open(local, "rb").read()
b = base64.b64encode(data).decode()
here = os.path.dirname(os.path.abspath(__file__))
N = 150_000
parts = [b[i:i + N] for i in range(0, len(b), N)]
for i, p in enumerate(parts):
    mode = "w" if i == 0 else "a"
    code = f"open({remote + '.b64'!r}, {mode!r}).write({p!r}); print('chunk {i+1}/{len(parts)}')"
    for attempt in range(3):
        r = subprocess.run([sys.executable, "-I", os.path.join(here, "mexec.py"), url, "-"], input=code, text=True, capture_output=True)
        if r.returncode == 0:
            print(r.stdout.strip()); break
        print("retry", i, r.stderr[-300:])
    else:
        sys.exit("upload failed")
fin = (f"import base64, hashlib; d = base64.b64decode(open({remote + '.b64'!r}).read()); "
       f"open({remote!r}, 'wb').write(d); import os; os.remove({remote + '.b64'!r}); print(hashlib.md5(d).hexdigest(), len(d))")
print(subprocess.run([sys.executable, "-I", os.path.join(here, "mexec.py"), url, "-c", fin], text=True, capture_output=True).stdout.strip())
print("local", hashlib.md5(data).hexdigest(), len(data))
