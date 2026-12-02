"""Train Scikit-learn Payment Delay Risk Classifier & Product Demand Forecaster.

Reads DATABASE_URL from backend/.env and saves model artifacts to analytics/models/.
"""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sqlalchemy import create_engine

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
MODELS_DIR = Path(__file__).resolve().parent / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(BACKEND_DIR / ".env")

FEATURE_COLUMNS = [
    "credit_utilization_ratio",
    "avg_days_past_due",
    "overdue_invoice_count",
    "order_frequency_30d",
    "unpaid_ratio",
]


def build_retailer_feature_frame(
    retailers_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    invoices_df: pd.DataFrame,
    payments_df: pd.DataFrame,
    as_of: date | None = None,
) -> pd.DataFrame:
    """Compute per-retailer ML features for payment delay risk scoring."""
    today = as_of or date.today()
    today_ts = pd.Timestamp(today)

    if retailers_df.empty:
        return pd.DataFrame(columns=["retailer_id", *FEATURE_COLUMNS, "is_high_risk"])

    inv = invoices_df.copy()
    if not inv.empty:
        inv["due_date"] = pd.to_datetime(inv["due_date"])
        inv["invoice_date"] = pd.to_datetime(inv["invoice_date"])
        inv["total_amount"] = inv["total_amount"].astype(float)
        inv["paid_amount"] = inv["paid_amount"].astype(float)
        inv["outstanding"] = (inv["total_amount"] - inv["paid_amount"]).clip(lower=0.0)

        # Latest payment date per invoice for delay calculation
        if not payments_df.empty:
            pay_dates = pd.to_datetime(payments_df["payment_date"], utc=True).dt.tz_localize(None)
            pay_agg = (
                payments_df.assign(payment_date=pay_dates)
                .groupby("invoice_id", as_index=False)["payment_date"]
                .max()
            )
            inv = inv.merge(pay_agg, on="invoice_id", how="left")
        else:
            inv["payment_date"] = pd.NaT

        # Days past due: if PAID use payment_date - due_date; otherwise today - due_date
        effective_dt = pd.to_datetime(
            inv["payment_date"].where(inv["payment_status"] == "PAID", today_ts)
        )
        inv["days_past_due"] = (
            (effective_dt - inv["due_date"]).dt.days.fillna(0).clip(lower=0)
        )
        inv["is_overdue_open"] = (inv["payment_status"] != "PAID") & (inv["due_date"] < today_ts)

        inv_stats = inv.groupby("retailer_id", as_index=False).agg(
            avg_days_past_due=("days_past_due", "mean"),
            overdue_invoice_count=("is_overdue_open", "sum"),
            total_invoiced=("total_amount", "sum"),
            total_outstanding=("outstanding", "sum"),
        )
    else:
        inv_stats = pd.DataFrame(
            columns=[
                "retailer_id",
                "avg_days_past_due",
                "overdue_invoice_count",
                "total_invoiced",
                "total_outstanding",
            ]
        )

    if not orders_df.empty:
        ord_df = orders_df.copy()
        ord_df["order_date"] = pd.to_datetime(ord_df["order_date"], utc=True).dt.tz_localize(None)
        span_days = max(30, int((today_ts - ord_df["order_date"].min()).days))
        ord_stats = (
            ord_df.groupby("retailer_id", as_index=False)["order_id"]
            .count()
            .rename(columns={"order_id": "order_count"})
        )
        ord_stats["order_frequency_30d"] = ord_stats["order_count"] / (span_days / 30.0)
    else:
        ord_stats = pd.DataFrame(columns=["retailer_id", "order_count", "order_frequency_30d"])

    df = retailers_df.copy()
    df["credit_limit"] = df["credit_limit"].astype(float).replace(0.0, 1.0)
    df["current_balance"] = df["current_balance"].astype(float)
    df["credit_utilization_ratio"] = (df["current_balance"] / df["credit_limit"]).clip(0.0, 2.0)

    df = df.merge(inv_stats, on="retailer_id", how="left").merge(
        ord_stats[["retailer_id", "order_frequency_30d"]],
        on="retailer_id",
        how="left",
    )

    df["avg_days_past_due"] = df["avg_days_past_due"].fillna(0.0)
    df["overdue_invoice_count"] = df["overdue_invoice_count"].fillna(0).astype(int)
    df["total_invoiced"] = df["total_invoiced"].fillna(0.0)
    df["total_outstanding"] = df["total_outstanding"].fillna(0.0)
    df["order_frequency_30d"] = df["order_frequency_30d"].fillna(0.0)
    df["unpaid_ratio"] = np.where(
        df["total_invoiced"] > 0,
        (df["total_outstanding"] / df["total_invoiced"]).clip(0.0, 1.0),
        0.0,
    )

    # Target label for supervised risk classification
    df["is_high_risk"] = (
        (df["avg_days_past_due"] >= 15.0)
        | (df["overdue_invoice_count"] >= 2)
        | (df["credit_utilization_ratio"] >= 0.75)
    ).astype(int)

    return df


def train_payment_risk_model(features_df: pd.DataFrame) -> Path:
    """Train RandomForestClassifier for payment delay risk and save to joblib."""
    X = features_df[FEATURE_COLUMNS].to_numpy(dtype=float)
    y = features_df["is_high_risk"].to_numpy(dtype=int)

    clf = RandomForestClassifier(
        n_estimators=120,
        max_depth=6,
        class_weight="balanced",
        random_state=42,
    )

    if len(features_df) >= 10 and len(np.unique(y)) > 1:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y
        )
        clf.fit(X_train, y_train)
        acc = accuracy_score(y_test, clf.predict(X_test))
        print(f"Payment Risk Classifier validation accuracy: {acc:.2%}")
        clf.fit(X, y)
    else:
        clf.fit(X, y)
        print("Payment Risk Classifier trained on full available dataset.")

    artifact_path = MODELS_DIR / "payment_risk.joblib"
    joblib.dump({"model": clf, "feature_columns": FEATURE_COLUMNS}, artifact_path)
    print(f"Saved payment risk model -> {artifact_path}")
    return artifact_path


def build_demand_forecasts(
    products_df: pd.DataFrame,
    orders_df: pd.DataFrame,
    order_items_df: pd.DataFrame,
) -> dict[int, dict[str, float]]:
    """Compute 14-day demand forecast per SKU using Pandas rolling averages & LinearRegression."""
    if products_df.empty:
        return {}

    forecasts: dict[int, dict[str, float]] = {}

    if orders_df.empty or order_items_df.empty:
        for _, prod in products_df.iterrows():
            forecasts[int(prod["product_id"])] = {
                "avg_daily_demand": 0.0,
                "projected_14d_demand": 0.0,
            }
        return forecasts

    merged = order_items_df.merge(
        orders_df[["order_id", "order_date", "status"]],
        on="order_id",
        how="inner",
    )
    merged = merged[merged["status"] != "CANCELLED"].copy()
    merged["order_date"] = pd.to_datetime(merged["order_date"], utc=True).dt.tz_localize(None)

    min_date = merged["order_date"].min().floor("D")
    max_date = merged["order_date"].max().floor("D")
    total_days = max(14, int((max_date - min_date).days) + 1)

    for _, prod in products_df.iterrows():
        pid = int(prod["product_id"])
        sku_sales = merged[merged["product_id"] == pid]

        if sku_sales.empty:
            forecasts[pid] = {"avg_daily_demand": 0.0, "projected_14d_demand": 0.0}
            continue

        weekly = (
            sku_sales.set_index("order_date")["quantity"]
            .resample("W")
            .sum()
            .astype(float)
        )
        rolling_weekly = float(weekly.rolling(window=min(4, len(weekly)), min_periods=1).mean().iloc[-1])

        if len(weekly) >= 3:
            X_idx = np.arange(len(weekly)).reshape(-1, 1)
            reg = LinearRegression().fit(X_idx, weekly.to_numpy())
            next_week_pred = max(0.0, float(reg.predict(np.array([[len(weekly)]]))[0]))
            blended_weekly = 0.6 * rolling_weekly + 0.4 * next_week_pred
        else:
            blended_weekly = rolling_weekly

        total_qty = float(sku_sales["quantity"].sum())
        historical_daily = total_qty / total_days
        avg_daily = max(0.0, 0.5 * (blended_weekly / 7.0) + 0.5 * historical_daily)
        projected_14d = round(avg_daily * 14.0, 2)

        forecasts[pid] = {
            "avg_daily_demand": round(avg_daily, 2),
            "projected_14d_demand": projected_14d,
        }

    return forecasts


def train_and_save_all() -> None:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL not found in backend/.env")

    engine = create_engine(db_url, pool_pre_ping=True)
    with engine.connect() as conn:
        retailers_df = pd.read_sql("SELECT * FROM retailers", conn)
        products_df = pd.read_sql("SELECT * FROM products", conn)
        orders_df = pd.read_sql("SELECT * FROM orders", conn)
        order_items_df = pd.read_sql("SELECT * FROM order_items", conn)
        invoices_df = pd.read_sql("SELECT * FROM invoices", conn)
        payments_df = pd.read_sql("SELECT * FROM payments", conn)

    features_df = build_retailer_feature_frame(
        retailers_df, orders_df, invoices_df, payments_df
    )
    train_payment_risk_model(features_df)

    demand_map = build_demand_forecasts(products_df, orders_df, order_items_df)
    demand_path = MODELS_DIR / "demand_forecast.joblib"
    joblib.dump({"sku_forecasts": demand_map}, demand_path)
    print(f"Saved demand forecast artifact ({len(demand_map)} SKUs) -> {demand_path}")


if __name__ == "__main__":
    train_and_save_all()
