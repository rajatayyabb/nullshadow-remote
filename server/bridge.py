"""FastAPI command bridge — serves the chat UI AND the command API on one port."""
import pathlib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from . import planner, executor, audit
from .discovery import load as load_catalog

app = FastAPI(title="NullShadow Remote Bridge", version="0.2.0")

# Permissive CORS (local/lab tool). Lock down for a public deployment.
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

WEB_DIR = pathlib.Path(__file__).resolve().parent.parent / "web"


class Command(BaseModel):
    text: str
    confirm: bool = False


@app.get("/health")
def health():
    cat = load_catalog()
    sec = sum(1 for v in cat.values() if v.get("category") != "other")
    return {"status": "online", "tools": len(cat), "security_tools": sec}


@app.get("/scope")
def scope():
    import yaml
    p = WEB_DIR.parent / "config" / "scope.yaml"
    return yaml.safe_load(p.read_text())


@app.post("/command")
def command(cmd: Command):
    audit.record("command", text=cmd.text, confirm=cmd.confirm)
    p = planner.plan(cmd.text)
    if not p.get("ok"):
        return JSONResponse(p, status_code=400)

    results = []
    for step in p["steps"]:
        res = executor.run(step["tool"], step.get("args", []),
                           step["target"], confirm=cmd.confirm)
        results.append({"step": step, "result": res})
        if res.get("needs_confirm"):
            break

    return {"ok": True, "target": p["target"], "brain": p.get("brain"),
            "results": results}


# Serve the chat UI at / (mounted last so the API routes above take priority).
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
