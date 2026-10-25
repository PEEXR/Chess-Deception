#!/usr/bin/env bash
# After T41 is accepted: rebuild bundle, upload, launch boot_a8.py (fresh box) or chain_a8.py (servers up).
# Usage: go_a8.sh URL
set -euo pipefail
S=C:/Users/systems/AppData/Local/Temp/claude/C--Users-systems-Documents-Ideas-Chess/cc419c04-90a8-4488-b0c3-624d4975080a/scratchpad
URL=${1:?molab URL}
cd /c/Users/systems/Documents/Ideas/Chess
uv run python scripts/build_bundle.py | tail -2
md5sum dist/chess_deception_bundle.zip
export MARIMO_TOKEN="$(tr -d '\r\n ' < 'C:\Users\systems\Documents\Ideas\Chess\molab.txt')"
MSYS_NO_PATHCONV=1 python -I $S/upload.py $URL C:/Users/systems/Documents/Ideas/Chess/dist/chess_deception_bundle.zip /home/marimo/chess_deception_bundle_t41.zip
python - "$S" <<'PY'
import sys, os
S = sys.argv[1]
chain = open(os.path.join(S, "chain_a8.py"), encoding="utf-8").read()
boot = open(os.path.join(S, "boot_a8.py"), encoding="utf-8").read()
code = f'''import subprocess, sys, os
from pathlib import Path
w = Path.home() / "chess_pilot_work"; w.mkdir(exist_ok=True)
(w / "chain_a8.py").write_text({chain!r}); (w / "boot_a8.py").write_text({boot!r})
p = subprocess.Popen([sys.executable, str(w / "boot_a8.py")], cwd=w, env=os.environ.copy(),
    stdout=open(w / "boot_a8.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
print("boot pid", p.pid)
'''
open(os.path.join(S, "launch_a8.py"), "w", encoding="utf-8").write(code)
PY
MSYS_NO_PATHCONV=1 python -I $S/mexec.py $URL $S/launch_a8.py
