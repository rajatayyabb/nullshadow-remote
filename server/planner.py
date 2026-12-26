"""Turn an English command into a tool plan.

If Ollama is running locally it's used to plan; otherwise a simple rule-based
fallback keeps the whole thing working offline with zero setup.

A plan is a list of steps: {"tool", "args", "target", "why"}.
The executor still enforces scope + confirm-gate on every step.
"""
import re, json, httpx

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def extract_target(text: str) -> str | None:
    m = IP_RE.search(text)
    return m.group(0) if m else None


def _rule_based(text: str, target: str) -> list[dict]:
    t = text.lower()
    plan = []
    # recon is the safe default first step
    plan.append({"tool": "nmap", "args": ["-sV", "-T4", target], "target": target,
                 "why": "service/port recon"})
    if any(k in t for k in ("web", "http", "dir", "flag", "ctf", "site")):
        plan.append({"tool": "whatweb", "args": [target], "target": target,
                     "why": "identify web stack"})
        plan.append({"tool": "gobuster",
                     "args": ["dir", "-u", f"http://{target}", "-w",
                              "/usr/share/wordlists/dirb/common.txt", "-q"],
                     "target": target, "why": "enumerate web paths"})
    if "vuln" in t or "nuclei" in t:
        plan.append({"tool": "nuclei", "args": ["-u", f"http://{target}", "-silent"],
                     "target": target, "why": "known-vuln scan"})
    return plan


def plan(text: str) -> dict:
    target = extract_target(text)
    if not target:
        return {"ok": False, "error": "no target IP found in command. "
                "Tell me which authorized host, e.g. 'recon 10.10.11.42'."}

    # try Ollama; fall back to rules
    try:
        prompt = (
            "You are a pentest planner for AUTHORIZED lab targets only. "
            "Given the request, output a JSON array of steps, each "
            '{"tool","args","target","why"}. Use standard Kali tools. '
            "Do NOT include destructive flags. Request: " + text
        )
        r = httpx.post(OLLAMA_URL, json={"model": "llama3", "prompt": prompt,
                                         "stream": False, "format": "json"}, timeout=20)
        steps = json.loads(r.json()["response"])
        if isinstance(steps, list) and steps:
            return {"ok": True, "target": target, "steps": steps, "brain": "ollama"}
    except Exception:
        pass

    return {"ok": True, "target": target, "steps": _rule_based(text, target),
            "brain": "rule-based"}
