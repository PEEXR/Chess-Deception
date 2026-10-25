BUTTON = "belief_button"
# Press a run button while a heartbeat thread keeps the HTTP stream alive.
# Usage: prepend `BUTTON = "<global name>"` to this file's text.
import threading, time
import marimo._code_mode as cm

_stop = threading.Event()
_out = sys.stdout if "sys" in dir() else __import__("sys").stdout


def _beat():
    t0 = time.monotonic()
    while not _stop.wait(10):
        print(f"[heartbeat {time.monotonic() - t0:.0f}s]", file=_out, flush=True)


threading.Thread(target=_beat, daemon=True).start()
try:
    async with cm.get_context() as ctx:
        ctx.set_ui_value(globals()[BUTTON], True)
finally:
    _stop.set()
print("PRESS_DONE", BUTTON)
