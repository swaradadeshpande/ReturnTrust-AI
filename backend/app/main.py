"""
main.py
-------
FastAPI application entrypoint. Run from the backend/ directory with:

    uvicorn app.main:app --reload --port 8000

All business logic lives in app/services/*; this file only wires routers
together and runs startup initialization (DB tables + seed rows).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.storage.db import init_db
from app.api import (
    health, returns, customers, cases, review, analytics,
    patterns, network, simulator, model_info, audit,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Return Risk & Trust Management Platform API",
    version="2.0",
    description="Explainable, gated return-abuse risk engine",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local hackathon demo only -- lock down for real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(returns.router)
app.include_router(customers.router)
app.include_router(cases.router)
app.include_router(review.router)
app.include_router(analytics.router)
app.include_router(patterns.router)
app.include_router(network.router)
app.include_router(simulator.router)
app.include_router(model_info.router)
app.include_router(audit.router)


@app.get("/")
def root():
    return {
        "service": "Return Risk & Trust Management Platform",
        "docs": "/docs",
        "health": "/api/health",
    }
