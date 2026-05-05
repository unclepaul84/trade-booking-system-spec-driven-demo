"""FastAPI application entrypoint."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import (
    accounts,
    exchanges,
    option_series,
    raw_messages,
    simulate,
    system,
    trades,
    underlyings,
)
from routers.auto_action_rules import router as auto_action_rules_router

app = FastAPI(title="Trade Booking System API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)

app.include_router(exchanges.router)
app.include_router(underlyings.router)
app.include_router(option_series.router)
app.include_router(accounts.router)
app.include_router(trades.router)
app.include_router(raw_messages.router)
app.include_router(simulate.router)
app.include_router(system.router)
app.include_router(auto_action_rules_router)
