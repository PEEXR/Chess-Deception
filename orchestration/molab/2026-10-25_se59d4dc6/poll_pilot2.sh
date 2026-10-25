#!/usr/bin/env bash
# Emit new pipeline.log lines + finished-game lines from pilot.log every 60 s; exit on PILOT_DONE or failure.
S=C:/Users/systems/AppData/Local/Temp/claude/C--Users-systems-Documents-Ideas-Chess/e59d4dc6-8368-4d87-a5f4-8bb62f567952/scratchpad
URL=${1:?molab URL}
export MARIMO_TOKEN="$(tr -d '\r\n ' < 'C:\Users\systems\Documents\Ideas\Chess\molab.txt')"
seen=0; fails=0
CODE='import subprocess; print(subprocess.run("cat ~/chess_pilot_work/pipeline.log 2>/dev/null; grep -aF /30] ~/chess_pilot_work/pilot.log 2>/dev/null; echo ===OUT; grep -E \"Traceback|Error\" ~/chess_pilot_work/boot_pilot.out ~/chess_pilot_work/pilot.log 2>/dev/null | tail -3", shell=True, capture_output=True, text=True).stdout)'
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
  [ -n "$err" ] && { echo "ERR: $err"; exit 0; }
  printf '%s\n' "$log" | grep -qE 'PILOT_DONE|NOT READY|abort|rc=[1-9]' && exit 0
  sleep 60
done
