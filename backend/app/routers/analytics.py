"""Analytics & ML Predictions API router (Admin only)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsSummaryResponse,
    DemandForecastItem,
    PaymentRiskItem,
)
from app.services import analytics_service

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary(
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> AnalyticsSummaryResponse:
    """Executive KPI summary and monthly sales trend (Admin only)."""
    return analytics_service.get_analytics_summary(db)


@router.get("/payment-risk", response_model=list[PaymentRiskItem])
def payment_risk(
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> list[PaymentRiskItem]:
    """Serve Scikit-learn payment delay risk scores per retailer (Admin only)."""
    return analytics_service.get_payment_risk_predictions(db)


@router.get("/demand-forecast", response_model=list[DemandForecastItem])
def demand_forecast(
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> list[DemandForecastItem]:
    """Serve 14-day SKU demand projections and stockout warnings (Admin only)."""
    return analytics_service.get_demand_forecast(db)
