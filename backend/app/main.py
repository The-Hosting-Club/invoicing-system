"""Invoicing System - FastAPI Backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.api.v1 import api_router
from app.db.base import engine, Base

# Import all models to ensure they are registered
from app.db import models


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Create tables (in production, use Alembic)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Invoicing System",
    description="Rechnungssystem fuer The Hosting Club",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "invoicing"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Invoicing System",
        "docs": "/docs",
        "health": "/health",
    }
