"""Scope-locked tool executor.

A single generic runner for ANY installed tool. Before running it enforces:
  1. target must be inside config/scope.yaml  -> else refused
  2. tool category not in `blocked`           -> else refused
  3. category in `confirm_required`            -> needs confirm=True
Everything is logged via audit.py.
"""
import ipaddress, subprocess, pathlib, yaml
from . import audit
from .discovery import load as load_catalog

SCOPE = pathlib.Path(__file__).resolve().parent.parent / "config" / "scope.yaml"


def _scope():
    return yaml.safe_load(SCOPE.read_text())


def in_scope(target: str) -> bool:
    """True if target (ip/host) falls inside an authorized range."""
    cfg = _scope()
    for entry in cfg.get("targets", []):
        entry = str(entry).strip()
        if entry == target:
            return True
        try:
            net = ipaddress.ip_network(entry, strict=False)
            if ipaddress.ip_address(target) in net:
                return True
        except ValueError:
            # hostname entry — exact match only
            if entry == target:
                return True
    return False


def run(tool: str, args: list[str], target: str, confirm: bool = False) -> dict:
    cfg = _scope()
    catalog = load_catalog()

    if tool not in catalog:
        return {"ok": False, "error": f"tool '{tool}' not found on this box"}

    if not in_scope(target):
        audit.record("refused_out_of_scope", tool=tool, target=target)
        return {"ok": False, "error": f"target {target} is NOT in your authorized scope — refused"}

    category = catalog[tool]["category"]

    if category in cfg.get("blocked", []):
        audit.record("refused_blocked", tool=tool, category=category, target=target)
        return {"ok": False, "error": f"category '{category}' is hard-blocked"}

    if category in cfg.get("confirm_required", []) and not confirm:
        audit.record("awaiting_confirm", tool=tool, category=category, target=target)
        return {"ok": False, "needs_confirm": True,
                "error": f"'{tool}' ({category}) needs your confirmation before running"}

    cmd = [catalog[tool]["path"], *args]
    audit.record("run", tool=tool, category=category, target=target, cmd=" ".join(cmd))
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=cfg.get("policy", {}).get("max_runtime_seconds", 900),
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        return {"ok": True, "tool": tool, "target": target, "output": out[-8000:]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"{tool} timed out"}
    except Exception as e:  # noqa
        return {"ok": False, "error": str(e)}
