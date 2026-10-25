SCRIPT = "deploy/serve_ao_gptoss.sh"
# Prepend SCRIPT = "deploy/serve_....sh". Launch detached in a new session.
import os, subprocess
leftover = [p for p in os.listdir('/proc') if p.isdigit()
            and b'vllm serve' in open(f'/proc/{p}/cmdline', 'rb').read().replace(b'\0', b' ')]
print('vllm serve procs before:', leftover)
_r = subprocess.run(['setsid', 'bash', SCRIPT], cwd=str(repo_root),
                    env=merged_env(env_for_repo(repo_root, settings['mode'])),
                    capture_output=True, text=True, start_new_session=True)
print(_r.returncode, _r.stdout.strip(), _r.stderr.strip())
print(subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader'],
                     capture_output=True, text=True).stdout.strip())
