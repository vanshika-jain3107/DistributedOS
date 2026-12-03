"""Pydantic v2 schemas for ML Predictive Analytics & KPI Summary."""

from decimal import Decimal

from pydantic import BaseModel


class SalesTrendPoint(BaseModel):
    """Monthly sales aggregation point."""

    month: str
    total_sales: Decimal
    order_count: int


class AnalyticsSummaryResponse(BaseModel):
    """Executive KPI summary."""

    total_sales: Decimal
    total_outstanding: Decimal
    overdue_amount: Decimal
    low_stock_count: int
    total_orders: int
    active_retailers: int
    sales_trend: list[SalesTrendPoint]
    daily_sales_trend: list[SalesTrendPoint] = []


class PaymentRiskItem(BaseModel):
    """Retailer payment delay risk prediction."""

    retailer_id: int
    business_name: str
    credit_limit: Decimal
    current_balance: Decimal
    credit_utilization_ratio: float
    avg_days_past_due: float
    overdue_invoice_count: int
    risk_score: float
    risk_tier: str


class DemandForecastItem(BaseModel):
    """SKU 14-day demand & stockout forecast."""

    product_id: int
    sku: str
    name: str
    category: str
    stock_quantity: int
    reorder_threshold: int
    avg_daily_demand: float
    projected_14d_demand: float
    days_until_stockout: float | None
    stockout_risk: str
