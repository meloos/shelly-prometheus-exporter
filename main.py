from __future__ import annotations

from fastapi import FastAPI, Response
from prometheus_client import CollectorRegistry, CONTENT_TYPE_LATEST, generate_latest

from shelly_exporter.collector import ShellyCollector
from shelly_exporter.config import get_settings

app = FastAPI(title="Shelly Gen2 Prometheus Exporter", version="1.0.1")

settings = get_settings()
registry = CollectorRegistry(auto_describe=True)
registry.register(ShellyCollector(settings=settings))


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "shelly-prometheus-exporter",
        "metrics": "/metrics",
        "health": "/healthz",
    }


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def metrics() -> Response:
    payload = generate_latest(registry)
    return Response(content=payload, media_type=CONTENT_TYPE_LATEST)
