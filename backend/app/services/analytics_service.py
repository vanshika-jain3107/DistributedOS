"""Analytics & ML inference service backed by MySQL and Scikit-learn artifacts."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import joblib
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.invoice import Invoice, PaymentStatus
from app.models.order import Order, OrderItem, OrderStatus
from app.models.payment import Payment
from app.models.product import Product
from app.models.retailer import Retailer
from app.schemas.analytics import (
    AnalyticsSummaryResponse,
    DemandForecastItem,
    PaymentRiskItem,
    SalesTrendPoint,
)

ROOT_DIR = Path(__file__).resolve().parents[3]
ANALYTICS_DIR = ROOT_DIR / "analytics"
MODELS_DIR = ANALYTICS_DIR / "models"

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from analytics.train_models import build_demand_forecasts, build_retailer_feature_frame  # noqa: E402


def _risk_tier(score: float) -> str:
    if score >= 0.70:
        return "HIGH"
    if score >= 0.40:
        return "MEDIUM"
    return "LOW"


def _stockout_risk(stock: int, reorder_threshold: int, days_until_stockout: float | None) -> str:
    if stock <= reorder_threshold or (days_until_stockout is not None and days_until_stockout <= 7.0):
        return "CRITICAL"
    if days_until_stockout is not None and days_until_stockout <= 14.0:
        return "WARNING"
    return "HEALTHY"


def get_analytics_summary(db: Session) -> AnalyticsSummaryResponse:
    """Aggregate executive KPIs and monthly sales trend directly from MySQL."""
    today = date.today()

    total_sales = (
        db.query(func.coalesce(func.sum(Order.total_amount), 0))
        .filter(Order.status != OrderStatus.CANCELLED)
        .scalar()
        or Decimal("0.00")
    )
    total_outstanding = (
        db.query(func.coalesce(func.sum(Retailer.current_balance), 0)).scalar()
        or Decimal("0.00")
    )
    overdue_amount = (
        db.query(func.coalesce(func.sum(Invoice.total_amount - Invoice.paid_amount), 0))
        .filter(Invoice.due_date < today, Invoice.payment_status != PaymentStatus.PAID)
        .scalar()
        or Decimal("0.00")
    )
    low_stock_count = (
        db.query(func.count(Product.product_id))
        .filter(Product.stock_quantity <= Product.reorder_threshold)
        .scalar()
        or 0
    )
    total_orders = (
        db.query(func.count(Order.order_id))
        .filter(Order.status != OrderStatus.CANCELLED)
        .scalar()
        or 0
    )
    active_retailers = db.query(func.count(Retailer.retailer_id)).scalar() or 0

    orders = (
        db.query(Order.order_date, Order.total_amount)
        .filter(Order.status != OrderStatus.CANCELLED)
        .all()
    )
    sales_trend: list[SalesTrendPoint] = []
    daily_sales_trend: list[SalesTrendPoint] = []
    if orders:
        ord_df = pd.DataFrame(
            [{"order_date": o[0], "total_amount": float(o[1])} for o in orders]
        )
        ord_df["order_dt"] = pd.to_datetime(ord_df["order_date"], utc=True).dt.tz_localize(None)
        ord_df["month"] = ord_df["order_dt"].dt.to_period("M").astype(str)
        grouped = (
            ord_df.groupby("month", as_index=False)
            .agg(total_sales=("total_amount", "sum"), order_count=("total_amount", "count"))
            .sort_values("month")
        )
        sales_trend = [
            SalesTrendPoint(
                month=row["month"],
                total_sales=Decimal(f"{row['total_sales']:.2f}"),
                order_count=int(row["order_count"]),
            )
            for _, row in grouped.iterrows()
        ]

        cutoff = pd.Timestamp(today - timedelta(days=89))
        recent_df = ord_df[ord_df["order_dt"] >= cutoff].copy()
        all_days = pd.date_range(end=pd.Timestamp(today), periods=90, freq="D").strftime("%Y-%m-%d")
        if not recent_df.empty:
            recent_df["day"] = recent_df["order_dt"].dt.strftime("%Y-%m-%d")
            daily_grouped = (
                recent_df.groupby("day")
                .agg(total_sales=("total_amount", "sum"), order_count=("total_amount", "count"))
                .reindex(all_days, fill_value=0)
                .reset_index()
                .rename(columns={"index": "day"})
            )
            daily_sales_trend = [
                SalesTrendPoint(
                    month=str(row["day"]),
                    total_sales=Decimal(f"{float(row['total_sales']):.2f}"),
                    order_count=int(row["order_count"]),
                )
                for _, row in daily_grouped.iterrows()
            ]

    return AnalyticsSummaryResponse(
        total_sales=Decimal(total_sales),
        total_outstanding=Decimal(total_outstanding),
        overdue_amount=max(Decimal("0.00"), Decimal(overdue_amount)),
        low_stock_count=int(low_stock_count),
        total_orders=int(total_orders),
        active_retailers=int(active_retailers),
        sales_trend=sales_trend,
        daily_sales_trend=daily_sales_trend,
    )


def get_payment_risk_predictions(db: Session) -> list[PaymentRiskItem]:
    """Score every retailer using the trained payment_risk.joblib classifier."""
    model_path = MODELS_DIR / "payment_risk.joblib"
    if not model_path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment risk model artifact not found. Run analytics/train_models.py first.",
        )

    artifact = joblib.load(model_path)
    clf = artifact["model"]
    feature_cols: list[str] = artifact["feature_columns"]

    retailers = db.query(Retailer).all()
    if not retailers:
        return []

    retailers_df = pd.DataFrame(
        [
            {
                "retailer_id": r.retailer_id,
                "business_name": r.business_name,
                "credit_limit": float(r.credit_limit),
                "current_balance": float(r.current_balance),
            }
            for r in retailers
        ]
    )
    orders_df = pd.DataFrame(
        [
            {"order_id": o.order_id, "retailer_id": o.retailer_id, "order_date": o.order_date}
            for o in db.query(Order).all()
        ]
    )
    invoices_df = pd.DataFrame(
        [
            {
                "invoice_id": i.invoice_id,
                "retailer_id": i.retailer_id,
                "invoice_date": i.invoice_date,
                "due_date": i.due_date,
                "total_amount": float(i.total_amount),
                "paid_amount": float(i.paid_amount),
                "payment_status": i.payment_status.value,
            }
            for i in db.query(Invoice).all()
        ]
    )
    payments_df = pd.DataFrame(
        [
            {"invoice_id": p.invoice_id, "payment_date": p.payment_date}
            for p in db.query(Payment).all()
        ]
    )

    features_df = build_retailer_feature_frame(
        retailers_df, orders_df, invoices_df, payments_df
    )
    X = features_df[feature_cols].to_numpy(dtype=float)

    if hasattr(clf, "predict_proba"):
        proba = clf.predict_proba(X)
        if proba.shape[1] == 2:
            scores = proba[:, 1]
        else:
            positive_class = int(clf.classes_[0]) == 1
            scores = proba[:, 0] if positive_class else (1.0 - proba[:, 0])
    else:
        scores = clf.predict(X).astype(float)

    results: list[PaymentRiskItem] = []
    for idx, row in features_df.iterrows():
        score = round(float(scores[idx]), 4)
        results.append(
            PaymentRiskItem(
                retailer_id=int(row["retailer_id"]),
                business_name=str(row["business_name"]),
                credit_limit=Decimal(f"{float(row['credit_limit']):.2f}"),
                current_balance=Decimal(f"{float(row['current_balance']):.2f}"),
                credit_utilization_ratio=round(float(row["credit_utilization_ratio"]), 4),
                avg_days_past_due=round(float(row["avg_days_past_due"]), 1),
                overdue_invoice_count=int(row["overdue_invoice_count"]),
                risk_score=score,
                risk_tier=_risk_tier(score),
            )
        )

    results.sort(key=lambda item: (item.risk_score, item.avg_days_past_due), reverse=True)
    return results


def get_demand_forecast(db: Session) -> list[DemandForecastItem]:
    """Compute 14-day demand projections and stockout urgency for all SKUs."""
    products = db.query(Product).all()
    if not products:
        return []

    products_df = pd.DataFrame(
        [
            {
                "product_id": p.product_id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category,
                "stock_quantity": p.stock_quantity,
                "reorder_threshold": p.reorder_threshold,
            }
            for p in products
        ]
    )
    orders_df = pd.DataFrame(
        [
            {"order_id": o.order_id, "order_date": o.order_date, "status": o.status.value}
            for o in db.query(Order).all()
        ]
    )
    order_items_df = pd.DataFrame(
        [
            {"order_id": oi.order_id, "product_id": oi.product_id, "quantity": oi.quantity}
            for oi in db.query(OrderItem).all()
        ]
    )

    forecasts = build_demand_forecasts(products_df, orders_df, order_items_df)

    items: list[DemandForecastItem] = []
    for prod in products:
        pred = forecasts.get(prod.product_id, {"avg_daily_demand": 0.0, "projected_14d_demand": 0.0})
        avg_daily = float(pred["avg_daily_demand"])
        projected_14d = float(pred["projected_14d_demand"])
        days_left = round(prod.stock_quantity / avg_daily, 1) if avg_daily > 0 else None
        risk = _stockout_risk(prod.stock_quantity, prod.reorder_threshold, days_left)

        items.append(
            DemandForecastItem(
                product_id=prod.product_id,
                sku=prod.sku,
                name=prod.name,
                category=prod.category,
                stock_quantity=prod.stock_quantity,
                reorder_threshold=prod.reorder_threshold,
                avg_daily_demand=avg_daily,
                projected_14d_demand=projected_14d,
                days_until_stockout=days_left,
                stockout_risk=risk,
            )
        )

    risk_order = {"CRITICAL": 0, "WARNING": 1, "HEALTHY": 2}
    items.sort(
        key=lambda i: (
            risk_order.get(i.stockout_risk, 3),
            i.days_until_stockout if i.days_until_stockout is not None else 9999.0,
        )
    )
    return items
