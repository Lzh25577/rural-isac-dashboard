"""Keep localtunnel alive — auto-restart on disconnect."""
import subprocess
import time
import sys

while True:
    print("[tunnel] Starting localtunnel...")
    proc = subprocess.Popen(
        ["npx", "--yes", "localtunnel", "--port", "5000"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1,
    )
    for line in proc.stdout:
        print(line, end="", flush=True)
    proc.wait()
    print("[tunnel] Disconnected. Restarting in 3s...")
    time.sleep(3)
