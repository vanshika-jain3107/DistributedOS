"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { fetchOverdueCollections } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { OverdueCollectionsResponse, OverdueInvoiceItem } from "@/lib/types";
import { PaymentModal } from "./PaymentModal";

interface CollectionsDashboardProps {
  invoiceBasePath: "/admin/invoices" | "/salesperson/invoices";
}

const BUCKET_STYLE: Record<string, string> = {
  "0-30": "bg-amber-100 text-amber-800",
  "31-60": "bg-orange-100 text-orange-800",
  "61-90": "bg-red-100 text-red-800",
  "90+": "bg-rose-200 text-rose-900",
};

export function CollectionsDashboard({ invoiceBasePath }: CollectionsDashboardProps) {
  const { token } = useAuth();
  const [report, setReport] = useState<OverdueCollectionsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeItem, setActiveItem] = useState<OverdueInvoiceItem | null>(null);

  const loadCollections = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchOverdueCollections(token);
      setReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load overdue collections.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadCollections();
    });
  }, [loadCollections]);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Collections Follow-Up</h2>
        <p className="text-sm text-slate-600">
          Past-due invoices grouped by aging bucket and sorted by overdue severity.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
          {error}
        </div>
      )}

      {report && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-semibold uppercase text-slate-500">Total Overdue</p>
            <p className="mt-1 text-2xl font-bold text-rose-700">
              ₹{Number(report.total_overdue_amount).toLocaleString()}
            </p>
            <p className="mt-1 text-xs text-slate-500">{report.total_overdue_count} invoices</p>
          </div>

          {report.buckets.map((b) => (
            <div key={b.bucket} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-semibold uppercase text-slate-500">
                {b.bucket} Days
              </p>
              <p className="mt-1 text-xl font-bold text-slate-900">
                ₹{Number(b.total_outstanding).toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">{b.count} invoices</p>
            </div>
          ))}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Invoice</th>
                <th className="px-4 py-3">Retailer</th>
                <th className="px-4 py-3">Due Date</th>
                <th className="px-4 py-3 text-right">Days Overdue</th>
                <th className="px-4 py-3">Aging Bucket</th>
                <th className="px-4 py-3 text-right">Outstanding</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    Loading overdue accounts...
                  </td>
                </tr>
              ) : !report || report.items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No overdue invoices right now.
                  </td>
                </tr>
              ) : (
                report.items.map((item) => (
                  <tr key={item.invoice_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-700">
                      INV-{item.invoice_id}
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{item.retailer_name}</p>
                      {item.retailer_phone && (
                        <p className="text-xs text-slate-500">{item.retailer_phone}</p>
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{item.due_date}</td>
                    <td className="px-4 py-3 text-right font-bold text-rose-700">
                      {item.days_past_due}d
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          BUCKET_STYLE[item.aging_bucket] ?? "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {item.aging_bucket} days
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-900">
                      ₹{Number(item.outstanding_amount).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex gap-2">
                        <Link
                          href={`${invoiceBasePath}/${item.invoice_id}`}
                          className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                        >
                          View
                        </Link>
                        <button
                          type="button"
                          onClick={() => setActiveItem(item)}
                          className="rounded-md bg-slate-900 px-2.5 py-1 text-xs font-semibold text-white hover:bg-slate-800"
                        >
                          Collect
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {activeItem && (
        <PaymentModal
          invoiceId={activeItem.invoice_id}
          retailerName={activeItem.retailer_name}
          outstandingAmount={Number(activeItem.outstanding_amount)}
          onClose={() => setActiveItem(null)}
          onSuccess={loadCollections}
        />
      )}
    </div>
  );
}
