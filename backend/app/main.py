"""DistributorOS FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import (
    activities,
    analytics,
    auth,
    collections,
    invoices,
    orders,
    payments,
    products,
    retailers,
    salespersons,
)

app = FastAPI(
    title="DistributorOS API",
    version="0.1.0",
    description="B2B Distributor & Retailer Management System API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(retailers.router)
app.include_router(products.router)
app.include_router(salespersons.router)
app.include_router(activities.router)
app.include_router(orders.router)
app.include_router(invoices.router)
app.include_router(payments.router)
app.include_router(collections.router)
app.include_router(analytics.router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Liveness probe endpoint."""
    return {"status": "ok"}
