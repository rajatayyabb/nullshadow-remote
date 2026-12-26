#!/usr/bin/env bash
# NullShadow Remote — start script (run on your Kali box)
set -e
cd "$(dirname "$0")"

echo "[*] Installing deps…"
pip install -r requirements.txt --break-system-packages -q

echo "[*] Discovering installed tools…"
python3 -m server.discovery

echo "[*] Starting bridge on :8787  (Ctrl-C to stop)"
echo "    Open web/index.html in a browser, or:"
echo "    python3 -m http.server 8080 --directory web"
python3 -m uvicorn server.bridge:app --host 0.0.0.0 --port 8787
