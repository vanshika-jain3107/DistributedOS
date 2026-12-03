"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { fetchInvoices } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Invoice, PaymentStatus } from "@/lib/types";
import { PaymentModal } from "./PaymentModal";

interface InvoicesManagerProps {
  basePath: "/admin/invoices" | "/salesperson/invoices";
}

const STATUS_BADGE: Record<PaymentStatus, string> = {
  UNPAID: "bg-red-100 text-red-800",
  PARTIAL: "bg-amber-100 text-amber-800",
  PAID: "bg-emerald-100 text-emerald-800",
  OVERDUE: "bg-rose-100 text-rose-800",
};

export function InvoicesManager({ basePath }: InvoicesManagerProps) {
  const { token } = useAuth();
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [statusFilter, setStatusFilter] = useState<PaymentStatus | "">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activePaymentInvoice, setActivePaymentInvoice] = useState<Invoice | null>(null);

  const loadInvoices = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchInvoices(token, statusFilter || undefined);
      setInvoices(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load invoices.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadInvoices();
    });
  }, [loadInvoices]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Invoices &amp; Payments</h2>
          <p className="text-sm text-slate-600">
            Invoices auto-generated from confirmed orders. Record partial or full payments.
          </p>
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as PaymentStatus | "")}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
        >
          <option value="">All Statuses</option>
          <option value="UNPAID">UNPAID</option>
          <option value="PARTIAL">PARTIAL</option>
          <option value="PAID">PAID</option>
          <option value="OVERDUE">OVERDUE</option>
        </select>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Invoice #</th>
                <th className="px-4 py-3">Retailer</th>
                <th className="px-4 py-3">Due Date</th>
                <th className="px-4 py-3 text-right">Total</th>
                <th className="px-4 py-3 text-right">Paid</th>
                <th className="px-4 py-3 text-right">Outstanding</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    Loading invoices...
                  </td>
                </tr>
              ) : invoices.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    No invoices found. Confirm an order to auto-generate an invoice.
                  </td>
                </tr>
              ) : (
                invoices.map((inv) => (
                  <tr key={inv.invoice_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-700">
                      INV-{inv.invoice_id}
                      <p className="font-sans font-normal text-slate-500">Order #{inv.order_id}</p>
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {inv.retailer_name ?? `Retailer #${inv.retailer_id}`}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{inv.due_date}</td>
                    <td className="px-4 py-3 text-right font-medium text-slate-900">
                      ₹{Number(inv.total_amount).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right text-slate-700">
                      ₹{Number(inv.paid_amount).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-900">
                      ₹{Number(inv.outstanding_amount).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_BADGE[inv.payment_status]}`}
                      >
                        {inv.payment_status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex gap-2">
                        <Link
                          href={`${basePath}/${inv.invoice_id}`}
                          className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                        >
                          View / Print
                        </Link>
                        {inv.payment_status !== "PAID" && (
                          <button
                            type="button"
                            onClick={() => setActivePaymentInvoice(inv)}
                            className="rounded-md bg-slate-900 px-2.5 py-1 text-xs font-semibold text-white hover:bg-slate-800"
                          >
                            Record Payment
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {activePaymentInvoice && (
        <PaymentModal
          invoiceId={activePaymentInvoice.invoice_id}
          retailerName={
            activePaymentInvoice.retailer_name ?? `Retailer #${activePaymentInvoice.retailer_id}`
          }
          outstandingAmount={Number(activePaymentInvoice.outstanding_amount)}
          onClose={() => setActivePaymentInvoice(null)}
          onSuccess={loadInvoices}
        />
      )}
    </div>
  );
}
