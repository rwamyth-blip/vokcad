from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from app.api.routes import router

app = FastAPI(title="CADCraft AI Copilot", version="1.1.0")
app.include_router(router, prefix="/api/v1")
WEB = Path(__file__).parent / "web"
app.mount("/static", StaticFiles(directory=WEB), name="static")

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    return (WEB / "index.html").read_text(encoding="utf-8")

@app.get("/health")
def health():
    return {"status": "ok", "version": "1.1.0", "cad_execution": "disabled"}
