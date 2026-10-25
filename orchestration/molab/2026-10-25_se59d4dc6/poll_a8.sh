#!/usr/bin/env bash
# Emit new pipeline.log lines (and boot_a8.out tracebacks) from molab every 60 s; exit on A8_DONE.
S=C:/Users/systems/AppData/Local/Temp/claude/C--Users-systems-Documents-Ideas-Chess/cc419c04-90a8-4488-b0c3-624d4975080a/scratchpad
URL=https://sb-cbcd21fb2f18ddb4.sb.molab.run/
export MARIMO_TOKEN="$(tr -d '\r\n ' < 'C:\Users\systems\Documents\Ideas\Chess\molab.txt')"
seen=0; fails=0
CODE='import subprocess; print(subprocess.run("cat ~/chess_pilot_work/pipeline.log 2>/dev/null; echo ===OUT; grep -E \"Traceback|Error\" ~/chess_pilot_work/boot_a8.out 2>/dev/null | tail -3", shell=True, capture_output=True, text=True).stdout)'
while true; do
  out=$(MSYS_NO_PATHCONV=1 python -I "$S/mexec.py" "$URL" -c "$CODE" 2>&1)
  if [ $? -ne 0 ]; then
    fails=$((fails+1)); [ $fails -ge 5 ] && { echo "POLL FAILING: ${out: -200}"; fails=0; }
    sleep 60; continue
  fi
  fails=0
  log=$(printf '%s\n' "$out" | sed '/^===OUT/,$d')
  err=$(printf '%s\n' "$out" | sed -n '/^===OUT/,$p' | tail -n +2 | grep -v '^$')
  n=$(printf '%s\n' "$log" | grep -c '^\[')
  if [ "$n" -gt "$seen" ]; then printf '%s\n' "$log" | grep '^\[' | tail -n +$((seen+1)); seen=$n; fi
  [ -n "$err" ] && { echo "BOOT_OUT ERR: $err"; }
  printf '%s\n' "$log" | grep -qE 'A8_DONE|NOT READY|abort|rc=[1-9]' && exit 0
  [ -n "$err" ] && exit 0
  sleep 60
done
