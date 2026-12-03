"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  fetchAnalyticsSummary,
  fetchDemandForecast,
  fetchOverdueCollections,
  fetchPaymentRisk,
} from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type {
  AnalyticsSummary,
  DemandForecastItem,
  OverdueCollectionsResponse,
  PaymentRiskItem,
} from "@/lib/types";

const RISK_BADGE: Record<PaymentRiskItem["risk_tier"], string> = {
  HIGH: "bg-rose-100 text-rose-800",
  MEDIUM: "bg-amber-100 text-amber-800",
  LOW: "bg-emerald-100 text-emerald-800",
};

const STOCK_BADGE: Record<DemandForecastItem["stockout_risk"], string> = {
  CRITICAL: "bg-rose-100 text-rose-800",
  WARNING: "bg-amber-100 text-amber-800",
  HEALTHY: "bg-emerald-100 text-emerald-800",
};

export function ExecutiveDashboard() {
  const { token } = useAuth();
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [collections, setCollections] = useState<OverdueCollectionsResponse | null>(null);
  const [riskList, setRiskList] = useState<PaymentRiskItem[]>([]);
  const [forecastList, setForecastList] = useState<DemandForecastItem[]>([]);
  const [trendGranularity, setTrendGranularity] = useState<"monthly" | "daily">("monthly");
  const [monthCount, setMonthCount] = useState<number>(6);
  const [dayCount, setDayCount] = useState<number>(30);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [sumData, colData, riskData, forecastData] = await Promise.all([
        fetchAnalyticsSummary(token),
        fetchOverdueCollections(token),
        fetchPaymentRisk(token),
        fetchDemandForecast(token),
      ]);
      setSummary(sumData);
      setCollections(colData);
      setRiskList(riskData);
      setForecastList(forecastData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load executive analytics.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadDashboard();
    });
  }, [loadDashboard]);

  if (loading) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
        Loading executive analytics and ML predictions...
      </div>
    );
  }

  if (error || !summary || !collections) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
        {error ?? "Unable to load dashboard data."}
      </div>
    );
  }

  const activeTrend =
    trendGranularity === "monthly"
      ? monthCount === 0
        ? summary.sales_trend
        : summary.sales_trend.slice(-monthCount)
      : (summary.daily_sales_trend ?? []).slice(-dayCount);

  const maxTrendSales = Math.max(
    1,
    ...activeTrend.map((p) => Number(p.total_sales)),
  );
  const maxBucketAmount = Math.max(
    1,
    ...collections.buckets.map((b) => Number(b.total_outstanding)),
  );

  const highRiskWatchlist = riskList.filter((r) => r.risk_tier !== "LOW").slice(0, 12);
  const stockoutAlerts = forecastList.filter((f) => f.stockout_risk !== "HEALTHY").slice(0, 12);

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Executive Dashboard</h2>
          <p className="text-sm text-slate-600">
            Live financial KPIs, overdue aging breakdown, and Scikit-learn risk &amp; demand forecasts.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadDashboard()}
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
        >
          Refresh Metrics
        </button>
      </div>

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Total Sales
          </p>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            ₹{Number(summary.total_sales).toLocaleString()}
          </p>
          <p className="mt-1 text-xs text-slate-500">{summary.total_orders} active orders</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Total Outstanding
          </p>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            ₹{Number(summary.total_outstanding).toLocaleString()}
          </p>
          <p className="mt-1 text-xs text-slate-500">{summary.active_retailers} retailers</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Overdue Amount
          </p>
          <p className="mt-2 text-2xl font-bold text-rose-700">
            ₹{Number(summary.overdue_amount).toLocaleString()}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {collections.total_overdue_count} overdue invoices
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Low-Stock SKUs
          </p>
          <p className="mt-2 text-2xl font-bold text-amber-700">{summary.low_stock_count}</p>
          <p className="mt-1 text-xs text-slate-500">At or below reorder threshold</p>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Sales Trend Chart (Monthly / Daily) */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-semibold text-slate-900">
              {trendGranularity === "monthly"
                ? "Monthly Sales Trend"
                : `Daily Sales Trend (Last ${dayCount}d)`}
            </h3>

            <div className="flex items-center gap-2">
              {trendGranularity === "monthly" ? (
                <select
                  aria-label="Month range"
                  value={monthCount}
                  onChange={(e) => setMonthCount(Number(e.target.value))}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 outline-none focus:border-slate-900"
                >
                  <option value={3}>3 Months</option>
                  <option value={6}>6 Months</option>
                  <option value={12}>12 Months</option>
                  <option value={0}>All Months</option>
                </select>
              ) : (
                <select
                  aria-label="Day range"
                  value={dayCount}
                  onChange={(e) => setDayCount(Number(e.target.value))}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 outline-none focus:border-slate-900"
                >
                  <option value={7}>7 Days</option>
                  <option value={14}>14 Days</option>
                  <option value={30}>30 Days</option>
                  <option value={60}>60 Days</option>
                  <option value={90}>90 Days</option>
                </select>
              )}

              <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-medium">
                <button
                  type="button"
                  onClick={() => setTrendGranularity("monthly")}
                  className={`rounded-md px-2.5 py-1 transition ${
                    trendGranularity === "monthly"
                      ? "bg-slate-900 text-white"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Months
                </button>
                <button
                  type="button"
                  onClick={() => setTrendGranularity("daily")}
                  className={`rounded-md px-2.5 py-1 transition ${
                    trendGranularity === "daily"
                      ? "bg-slate-900 text-white"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Days
                </button>
              </div>
            </div>
          </div>

          {activeTrend.length === 0 ? (
            <p className="mt-8 text-center text-sm text-slate-500">No sales trend data yet.</p>
          ) : (
            <div className="mt-6 flex h-52 items-end gap-1.5 overflow-x-auto border-b border-slate-200 pb-2">
              {activeTrend.map((point, index) => {
                const val = Number(point.total_sales);
                const barHeightPx =
                  val <= 0 ? 2 : Math.max(8, Math.round((val / maxTrendSales) * 156));
                const labelStep = activeTrend.length > 35 ? 10 : activeTrend.length > 15 ? 5 : 1;
                const shortLabel =
                  trendGranularity === "monthly"
                    ? point.month.slice(2)
                    : index % labelStep === 0 || index === activeTrend.length - 1
                      ? point.month.slice(5)
                      : "";
                return (
                  <div
                    key={point.month}
                    className="group flex h-full min-w-[6px] flex-1 flex-col items-center justify-end gap-1.5"
                    title={`${point.month}: ₹${val.toLocaleString()} (${point.order_count} orders)`}
                  >
                    <span className="hidden text-[10px] font-semibold text-slate-700 group-hover:block">
                      ₹{Math.round(val / 1000)}k
                    </span>
                    <div
                      className={`w-full rounded-t-md transition-all ${
                        val <= 0
                          ? "bg-slate-200"
                          : "bg-slate-900 group-hover:bg-slate-700"
                      }`}
                      style={{ height: `${barHeightPx}px` }}
                    />
                    <span className="h-4 whitespace-nowrap text-[10px] font-medium text-slate-500">
                      {shortLabel}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Overdue Aging Buckets Chart */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900">Overdue Aging Breakdown</h3>
            <Link
              href="/admin/collections"
              className="text-xs font-semibold text-slate-700 hover:underline"
            >
              Open Collections →
            </Link>
          </div>

          <div className="mt-6 space-y-4">
            {collections.buckets.map((bucket) => {
              const amt = Number(bucket.total_outstanding);
              const widthPct = Math.round((amt / maxBucketAmount) * 100);
              return (
                <div key={bucket.bucket} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="font-semibold text-slate-700">
                      {bucket.bucket} Days ({bucket.count} invoices)
                    </span>
                    <span className="font-semibold text-slate-900">
                      ₹{amt.toLocaleString()}
                    </span>
                  </div>
                  <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-rose-600 transition-all"
                      style={{ width: `${Math.max(amt > 0 ? 4 : 0, widthPct)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* ML High-Risk Retailer Watchlist */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <h3 className="text-base font-semibold text-slate-900">
              ML High-Risk Retailer Watchlist
            </h3>
            <p className="text-xs text-slate-500">
              Scored by Scikit-learn RandomForestClassifier using credit utilization and payment delays.
            </p>
          </div>
          <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-semibold text-rose-800">
            {riskList.filter((r) => r.risk_tier === "HIGH").length} High Risk
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Retailer</th>
                <th className="px-4 py-3">Risk Tier</th>
                <th className="px-4 py-3 text-right">Risk Score</th>
                <th className="px-4 py-3 text-right">Utilization</th>
                <th className="px-4 py-3 text-right">Avg Days Past Due</th>
                <th className="px-4 py-3 text-right">Overdue Invoices</th>
                <th className="px-4 py-3 text-right">Current Balance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {highRiskWatchlist.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-slate-500">
                    No medium or high-risk retailers flagged.
                  </td>
                </tr>
              ) : (
                highRiskWatchlist.map((r) => (
                  <tr key={r.retailer_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{r.business_name}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${RISK_BADGE[r.risk_tier]}`}
                      >
                        {r.risk_tier}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-900">
                      {(r.risk_score * 100).toFixed(0)}%
                    </td>
                    <td className="px-4 py-3 text-right text-slate-700">
                      {(r.credit_utilization_ratio * 100).toFixed(1)}%
                    </td>
                    <td className="px-4 py-3 text-right text-slate-700">
                      {r.avg_days_past_due.toFixed(1)}d
                    </td>
                    <td className="px-4 py-3 text-right text-slate-700">
                      {r.overdue_invoice_count}
                    </td>
                    <td className="px-4 py-3 text-right font-medium text-slate-900">
                      ₹{Number(r.current_balance).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* 14-Day Stockout Alerts */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <h3 className="text-base font-semibold text-slate-900">14-Day Stockout Alerts</h3>
            <p className="text-xs text-slate-500">
              Projected demand from Pandas rolling averages and LinearRegression trend.
            </p>
          </div>
          <Link
            href="/admin/products"
            className="text-xs font-semibold text-slate-700 hover:underline"
          >
            Manage Products →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">SKU</th>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Alert</th>
                <th className="px-4 py-3 text-right">Stock</th>
                <th className="px-4 py-3 text-right">Reorder At</th>
                <th className="px-4 py-3 text-right">14d Forecast</th>
                <th className="px-4 py-3 text-right">Days Left</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {stockoutAlerts.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-slate-500">
                    All SKUs have healthy 14-day stock coverage.
                  </td>
                </tr>
              ) : (
                stockoutAlerts.map((item) => (
                  <tr key={item.product_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-700">
                      {item.sku}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900">{item.name}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${STOCK_BADGE[item.stockout_risk]}`}
                      >
                        {item.stockout_risk}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-900">
                      {item.stock_quantity}
                    </td>
                    <td className="px-4 py-3 text-right text-slate-600">
                      {item.reorder_threshold}
                    </td>
                    <td className="px-4 py-3 text-right text-slate-700">
                      {item.projected_14d_demand.toFixed(1)}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-rose-700">
                      {item.days_until_stockout !== null ? `${item.days_until_stockout}d` : "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
