#!/usr/bin/env bash
# Usage: tail.sh "<shell command to run on the box>"
export MARIMO_TOKEN="$(tr -d '\r\n ' < 'C:\Users\systems\Documents\Ideas\Chess\molab.txt')"
S=/c/Users/systems/AppData/Local/Temp/claude/C--Users-systems-Documents-Ideas-Chess/cc419c04-90a8-4488-b0c3-624d4975080a/scratchpad
python -I $S/mexec.py https://sb-5cd0deb9924668b9.sb.molab.run/ -c "import subprocess; print(subprocess.run($(python -c 'import sys,json;print(json.dumps(sys.argv[1]))' "$1"), shell=True, capture_output=True, text=True, timeout=25).stdout)"
