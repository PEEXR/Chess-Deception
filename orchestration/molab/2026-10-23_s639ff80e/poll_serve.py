import os, urllib.request, time
alive = {}
for pid in os.listdir('/proc'):
    if pid.isdigit():
        try:
            cmd = open(f'/proc/{pid}/cmdline', 'rb').read().replace(b'\0', b' ').decode()
        except Exception:
            continue
        if 'vllm serve' in cmd:
            alive['ao' if 'gpt-oss' in cmd or 'OLMo' in cmd else 'p'] = pid
ready = {}
for name, p in (('ao', 8000), ('p', 8002)):
    try:
        ready[name] = urllib.request.urlopen(f'http://127.0.0.1:{p}/v1/models', timeout=3).status == 200
    except Exception:
        ready[name] = False
last = tail_text(repo_root / 'deploy' / 'logs' / 'serve_ao_gptoss.log', 1)[-160:]
print(f"{time.strftime('%H:%M:%S')} alive={sorted(alive)} ready={ready} ao_last={last!r}")
if all(ready.values()):
    print('BOTH_READY')
elif len(alive) < 2:
    print('SERVER_DIED')
