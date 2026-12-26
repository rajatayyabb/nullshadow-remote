# NullShadow Remote

Drive your **own** Kali Linux box from a phone, laptop, or any browser using
plain-English commands. An AI brain turns your command into a plan, runs the
right tools on your authorized/lab targets, and sends the result back.

> **Scope-bound by design.** NullShadow Remote only touches targets you have
> explicitly authorized (your CTF boxes, your lab network, machines you have
> written permission to test). Out-of-scope targets are refused. Offensive /
> destructive steps pause for your confirmation. Everything is logged.
>
> This is a learning + authorized-testing tool. Don't point it at anything you
> don't own or have permission to test.

---

## Architecture

```
  Phone / Laptop / Browser              Cloud relay (optional, free)        Home Kali
  ┌──────────────────┐                  ┌──────────────────┐               ┌─────────────────────┐
  │  web chat client  │  ── https ──▶   │  message relay    │  ── mesh ──▶  │  bridge (FastAPI)   │
  │  "solve this CTF"  │                 │  (Oracle/Tailscale)│               │   ├─ planner (AI)   │
  └──────────────────┘                  └──────────────────┘               │   ├─ executor (scope)│
                                                                            │   ├─ discovery       │
                                                                            │   └─ audit log       │
                                                                            └─────────────────────┘
```

For Slice 1 you can skip the cloud relay and run the bridge directly on the
Kali box, reaching it over Tailscale.

## Components (Slice 1 — this release)

| File | Role |
|------|------|
| `server/bridge.py`    | FastAPI server: receives a command, returns a streamed plan + results |
| `server/planner.py`   | Turns English into a tool plan (uses Ollama if present, else rule-based) |
| `server/executor.py`  | Runs a tool **only** if target is in scope; gates offensive steps |
| `server/discovery.py` | Scans the box for installed security tools, builds a catalog |
| `server/audit.py`     | Append-only log of every action |
| `config/scope.yaml`   | Your allowlist of authorized targets + policy |
| `web/index.html`      | Chat client (open in any browser / add to phone home screen) |

## Run (on the Kali box) — one command

```bash
bash setup-kali.sh
```

This installs deps + Tailscale, discovers your tools, and starts the server.
The bridge now serves BOTH the chat UI and the API on one port (8787).

One-time, connect this box to your private mesh so your phone can reach it:

```bash
sudo tailscale up      # open the printed URL, log in (free)
tailscale ip -4        # note the 100.x.x.x address
```

Then open on any device (phone needs the free Tailscale app, same login):

```
http://<that-100.x.x.x>:8787
```

Edit `config/scope.yaml` first and add your authorized targets (CTF/lab IPs).
Local testing without Tailscale: open http://127.0.0.1:8787 on the Kali box itself.

## Roadmap

- **v0.1** (this) — scope-locked executor, bridge, discovery, chat client, audit, confirm-gate.
- **v0.2** — Ollama planner, more tool adapters, structured findings store.
- **v0.3** — category agents (recon / web / password / forensics).
- **v0.4** — cloud relay + Tailscale, PWA install, mobile UI.
- **v0.5** — dashboard, attack-surface map, auto PDF report.
- **v1.0** — plugin system (auto-discovered tools become usable), open-source release.

## Safety model

1. **Scope allowlist** — executor refuses any target not in `scope.yaml`.
2. **Confirm-gate** — tools in offensive categories require an explicit `confirm=true`.
3. **Audit log** — every command, target, and tool invocation is recorded.
4. **No credential handling** — the app never stores your passwords or keys in plaintext;
   API keys for connectors live in your local `.env`, never in the repo.
