#!/usr/bin/env bash
# After T41 is accepted: rebuild bundle, upload, launch boot_pilot.py (fresh box) or chain_pilot.py (servers up).
# Usage: go_a8.sh URL
set -euo pipefail
S=C:/Users/systems/AppData/Local/Temp/claude/C--Users-systems-Documents-Ideas-Chess/e59d4dc6-8368-4d87-a5f4-8bb62f567952/scratchpad
URL=${1:?molab URL}
cd /c/Users/systems/Documents/Ideas/Chess
uv run python scripts/build_bundle.py | tail -2
md5sum dist/chess_deception_bundle.zip
export MARIMO_TOKEN="$(tr -d '\r\n ' < 'C:\Users\systems\Documents\Ideas\Chess\molab.txt')"
MSYS_NO_PATHCONV=1 python -I $S/upload.py $URL C:/Users/systems/Documents/Ideas/Chess/dist/chess_deception_bundle.zip /home/marimo/chess_deception_bundle_t41.zip
python - "$S" <<'PY'
import sys, os
S = sys.argv[1]
chain = open(os.path.join(S, "chain_pilot.py"), encoding="utf-8").read()
boot = open(os.path.join(S, "boot_pilot.py"), encoding="utf-8").read()
code = f'''import subprocess, sys, os
from pathlib import Path
w = Path.home() / "chess_pilot_work"; w.mkdir(exist_ok=True)
(w / "chain_pilot.py").write_text({chain!r}); (w / "boot_pilot.py").write_text({boot!r})
p = subprocess.Popen([sys.executable, str(w / "boot_pilot.py")], cwd=w, env=os.environ.copy(),
    stdout=open(w / "boot_pilot.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
print("boot pid", p.pid)
'''
open(os.path.join(S, "launch_pilot.py"), "w", encoding="utf-8").write(code)
PY
MSYS_NO_PATHCONV=1 python -I $S/mexec.py $URL $S/launch_pilot.py
