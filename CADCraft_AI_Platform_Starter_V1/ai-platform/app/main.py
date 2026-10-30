from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(
    title="CADCraft AI Platform Gateway",
    description="Starter API. CAD execution is disabled until a verified adapter is implemented.",
    version="0.1.0",
)
app.include_router(router, prefix="/api/v1")

@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "cadcraft-ai-gateway", "cad_execution": "disabled"}
