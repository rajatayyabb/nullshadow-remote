#!/usr/bin/env bash
# NullShadow Remote — one-command setup for your Kali box.
# Run from inside the nullshadow-remote folder:  bash setup-kali.sh
set -e
cd "$(dirname "$0")"

echo "==> [1/4] Installing Python dependencies…"
pip install -r requirements.txt --break-system-packages -q

echo "==> [2/4] Installing Tailscale (if missing)…"
if ! command -v tailscale >/dev/null 2>&1; then
  curl -fsSL https://tailscale.com/install.sh | sh
else
  echo "    Tailscale already installed."
fi

echo "==> [3/4] Discovering installed security tools…"
python3 -m server.discovery

echo "==> [4/4] Setup done."
echo
echo "   NEXT (one time): connect this Kali to your private network:"
echo "      sudo tailscale up        # open the printed URL, log in"
echo "      tailscale ip -4          # note the 100.x.x.x address"
echo
echo "   THEN start the server (UI + API on one port):"
echo "      python3 -m uvicorn server.bridge:app --host 0.0.0.0 --port 8787"
echo
echo "   On your PHONE (Tailscale app installed + same login):"
echo "      open:  http://<that-100.x.x.x>:8787"
echo
read -p "Start the server now? [Y/n] " yn
if [[ "$yn" != "n" && "$yn" != "N" ]]; then
  echo "Starting on http://0.0.0.0:8787  (Ctrl-C to stop)"
  python3 -m uvicorn server.bridge:app --host 0.0.0.0 --port 8787
fi
