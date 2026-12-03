"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { fetchInvoiceDetail } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { InvoiceDetail } from "@/lib/types";
import { PaymentModal } from "./PaymentModal";

interface InvoiceDetailViewProps {
  invoiceId: number;
  backHref: "/admin/invoices" | "/salesperson/invoices";
}

export function InvoiceDetailView({ invoiceId, backHref }: InvoiceDetailViewProps) {
  const { token } = useAuth();
  const [invoice, setInvoice] = useState<InvoiceDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [paymentModalOpen, setPaymentModalOpen] = useState(false);

  const loadDetail = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchInvoiceDetail(token, invoiceId);
      setInvoice(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load invoice.");
    } finally {
      setLoading(false);
    }
  }, [invoiceId, token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadDetail();
    });
  }, [loadDetail]);

  if (loading) {
    return <p className="text-sm text-slate-600">Loading invoice...</p>;
  }

  if (error || !invoice) {
    return (
      <div className="space-y-4">
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error ?? "Invoice not found."}
        </div>
        <Link href={backHref} className="text-sm font-medium text-slate-900 hover:underline">
          ← Back to Invoices
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 print:hidden">
        <Link href={backHref} className="text-sm font-medium text-slate-600 hover:text-slate-900">
          ← Back to Invoices
        </Link>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => window.print()}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Print Invoice
          </button>
          {invoice.payment_status !== "PAID" && (
            <button
              type="button"
              onClick={() => setPaymentModalOpen(true)}
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
            >
              Record Payment
            </button>
          )}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm print:border-none print:p-0 print:shadow-none">
        <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-6 sm:flex-row">
          <div>
            <span className="rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-semibold tracking-wide text-white">
              DistributorOS
            </span>
            <h2 className="mt-3 text-2xl font-bold text-slate-900">
              Invoice INV-{invoice.invoice_id}
            </h2>
            <p className="text-sm text-slate-500">Linked Order #{invoice.order_id}</p>
          </div>

          <div className="text-sm sm:text-right">
            <p className="text-slate-500">
              Invoice Date: <span className="font-medium text-slate-900">{invoice.invoice_date}</span>
            </p>
            <p className="text-slate-500">
              Due Date: <span className="font-medium text-slate-900">{invoice.due_date}</span>
            </p>
            <p className="mt-1">
              Status:{" "}
              <span className="font-semibold text-slate-900">{invoice.payment_status}</span>
            </p>
          </div>
        </div>

        <div className="mt-6 border-b border-slate-200 pb-6">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Bill To</p>
          <p className="mt-1 text-base font-semibold text-slate-900">
            {invoice.retailer_name ?? `Retailer #${invoice.retailer_id}`}
          </p>
          {invoice.retailer_contact && (
            <p className="text-sm text-slate-600">Attn: {invoice.retailer_contact}</p>
          )}
          {invoice.retailer_phone && (
            <p className="text-sm text-slate-600">Phone: {invoice.retailer_phone}</p>
          )}
          {invoice.retailer_address && (
            <p className="text-sm text-slate-600">{invoice.retailer_address}</p>
          )}
        </div>

        <div className="mt-6">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Line Items
          </h3>
          <table className="mt-3 min-w-full divide-y divide-slate-200 text-sm">
            <thead>
              <tr className="text-left text-xs font-semibold uppercase text-slate-500">
                <th className="py-2">Product</th>
                <th className="py-2 text-right">Qty</th>
                <th className="py-2 text-right">Unit Price</th>
                <th className="py-2 text-right">Subtotal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {invoice.items.map((item) => (
                <tr key={item.item_id}>
                  <td className="py-2.5 text-slate-900">
                    {item.product_name ?? `Product #${item.product_id}`}{" "}
                    {item.product_sku && (
                      <span className="text-xs text-slate-500">({item.product_sku})</span>
                    )}
                  </td>
                  <td className="py-2.5 text-right text-slate-700">{item.quantity}</td>
                  <td className="py-2.5 text-right text-slate-700">
                    ₹{Number(item.unit_price).toLocaleString()}
                  </td>
                  <td className="py-2.5 text-right font-medium text-slate-900">
                    ₹{Number(item.subtotal).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-6 flex justify-end border-t border-slate-200 pt-4">
          <div className="w-full max-w-xs space-y-1.5 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-600">Invoice Total</span>
              <span className="font-medium text-slate-900">
                ₹{Number(invoice.total_amount).toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-600">Paid Amount</span>
              <span className="font-medium text-emerald-700">
                ₹{Number(invoice.paid_amount).toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between border-t border-slate-200 pt-1.5 text-base font-bold text-slate-900">
              <span>Balance Due</span>
              <span>₹{Number(invoice.outstanding_amount).toLocaleString()}</span>
            </div>
          </div>
        </div>

        {invoice.payments.length > 0 && (
          <div className="mt-8 border-t border-slate-200 pt-6">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
              Payment History
            </h3>
            <table className="mt-3 min-w-full divide-y divide-slate-200 text-sm">
              <thead>
                <tr className="text-left text-xs font-semibold uppercase text-slate-500">
                  <th className="py-2">Date</th>
                  <th className="py-2">Mode</th>
                  <th className="py-2">Recorded By</th>
                  <th className="py-2 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {invoice.payments.map((p) => (
                  <tr key={p.payment_id}>
                    <td className="py-2 text-slate-600">
                      {new Date(p.payment_date).toLocaleString()}
                    </td>
                    <td className="py-2 text-slate-800">{p.payment_mode}</td>
                    <td className="py-2 text-slate-600">
                      {p.recorded_by_name ?? `User #${p.recorded_by}`}
                    </td>
                    <td className="py-2 text-right font-medium text-slate-900">
                      ₹{Number(p.amount_paid).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {paymentModalOpen && (
        <PaymentModal
          invoiceId={invoice.invoice_id}
          retailerName={invoice.retailer_name ?? `Retailer #${invoice.retailer_id}`}
          outstandingAmount={Number(invoice.outstanding_amount)}
          onClose={() => setPaymentModalOpen(false)}
          onSuccess={loadDetail}
        />
      )}
    </div>
  );
}
