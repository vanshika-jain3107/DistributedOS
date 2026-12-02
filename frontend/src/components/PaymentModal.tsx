"use client";

import React, { useState } from "react";
import { recordPayment } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { PaymentMode } from "@/lib/types";

interface PaymentModalProps {
  invoiceId: number;
  retailerName: string;
  outstandingAmount: number;
  onClose: () => void;
  onSuccess: () => Promise<void>;
}

const PAYMENT_MODES: PaymentMode[] = ["UPI", "BANK_TRANSFER", "CASH", "CHEQUE"];

export function PaymentModal({
  invoiceId,
  retailerName,
  outstandingAmount,
  onClose,
  onSuccess,
}: PaymentModalProps) {
  const { token } = useAuth();
  const [amountPaid, setAmountPaid] = useState<string>(outstandingAmount.toFixed(2));
  const [paymentMode, setPaymentMode] = useState<PaymentMode>("UPI");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setSaving(true);
    setError(null);

    try {
      await recordPayment(token, {
        invoice_id: invoiceId,
        amount_paid: Number(amountPaid),
        payment_mode: paymentMode,
      });
      await onSuccess();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record payment.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 px-4 print:hidden">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
        <h3 className="text-lg font-semibold text-slate-900">
          Record Payment — Invoice #{invoiceId}
        </h3>
        <p className="mt-1 text-sm text-slate-600">
          {retailerName} • Outstanding:{" "}
          <span className="font-semibold text-slate-900">
            ₹{outstandingAmount.toLocaleString(undefined, { minimumFractionDigits: 2 })}
          </span>
        </p>

        {error && (
          <div className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">
              Amount Paid (₹) — Partial or Full
            </label>
            <input
              type="number"
              required
              min="0.01"
              max={outstandingAmount}
              step="0.01"
              value={amountPaid}
              onChange={(e) => setAmountPaid(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Payment Mode</label>
            <select
              value={paymentMode}
              onChange={(e) => setPaymentMode(e.target.value as PaymentMode)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
            >
              {PAYMENT_MODES.map((mode) => (
                <option key={mode} value={mode}>
                  {mode}
                </option>
              ))}
            </select>
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
            >
              {saving ? "Recording..." : "Save Payment"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
