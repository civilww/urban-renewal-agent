"""Minimal API entry point. RAG routes are added only after ingestion is implemented."""

from fastapi import FastAPI

from urban_renewal_agent import __version__

app = FastAPI(title="Urban Renewal Agent API", version=__version__)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Return process health without connecting to external services."""

    return {"status": "ok", "version": __version__}
