"""
main.py
-------
FastAPI application entrypoint. Run from the backend/ directory with:

    uvicorn app.main:app --reload --port 8000

All business logic lives in app/services/*; this file only wires routers
together, configures CORS and runs startup initialization.

Every router except `health` and `auth/login` requires a valid Bearer token
and a specific permission (see app/auth/permissions.py).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    analytics, audit, auth, cases, customers, demo, health, model_info,
    network, patterns, returns, review, simulator, users,
)
from app.config import CORS_ORIGINS
from app.storage.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ReturnTrust AI API",
    version="3.0",
    description="Explainable, human-gated e-commerce return-abuse risk platform "
                "(FastAPI + XGBoost + SHAP + PostgreSQL).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,           # Bearer tokens, not cookies
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Total-Count"],
)

for module in (health, auth, users, returns, customers, cases, review, analytics,
               patterns, network, simulator, model_info, audit, demo):
    app.include_router(module.router)


@app.get("/")
def root():
    return {
        "service": "ReturnTrust AI",
        "docs": "/docs",
        "health": "/api/health",
    }
