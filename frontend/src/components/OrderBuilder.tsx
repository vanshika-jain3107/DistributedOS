"use client";

import React, { useMemo, useState } from "react";
import { createOrder } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Product, Retailer } from "@/lib/types";

interface OrderBuilderProps {
  retailers: Retailer[];
  products: Product[];
  onOrderCreated: () => Promise<void>;
}

interface DraftLineItem {
  product_id: string;
  quantity: number;
}

export function OrderBuilder({ retailers, products, onOrderCreated }: OrderBuilderProps) {
  const { token } = useAuth();
  const [retailerId, setRetailerId] = useState<string>(
    retailers.length > 0 ? String(retailers[0].retailer_id) : "",
  );
  const [lines, setLines] = useState<DraftLineItem[]>([
    { product_id: products.length > 0 ? String(products[0].product_id) : "", quantity: 1 },
  ]);
  const [confirmImmediately, setConfirmImmediately] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectedRetailer = useMemo(
    () => retailers.find((r) => String(r.retailer_id) === retailerId) ?? null,
    [retailerId, retailers],
  );

  const productMap = useMemo(() => {
    const map = new Map<string, Product>();
    for (const p of products) {
      map.set(String(p.product_id), p);
    }
    return map;
  }, [products]);

  const { orderTotal, hasStockIssue } = useMemo(() => {
    let total = 0;
    let stockIssue = false;
    const requestedByProduct = new Map<string, number>();

    for (const line of lines) {
      const product = productMap.get(line.product_id);
      if (!product) continue;
      const qty = Math.max(0, Number(line.quantity) || 0);
      total += Number(product.unit_price) * qty;
      requestedByProduct.set(line.product_id, (requestedByProduct.get(line.product_id) ?? 0) + qty);
    }

    for (const [pid, qty] of requestedByProduct.entries()) {
      const product = productMap.get(pid);
      if (product && qty > product.stock_quantity) {
        stockIssue = true;
      }
    }

    return { orderTotal: total, hasStockIssue: stockIssue };
  }, [lines, productMap]);

  const creditLimit = selectedRetailer ? Number(selectedRetailer.credit_limit) : 0;
  const currentBalance = selectedRetailer ? Number(selectedRetailer.current_balance) : 0;
  const availableCredit = Math.max(0, creditLimit - currentBalance);
  const projectedBalance = currentBalance + orderTotal;
  const exceedsCreditLimit = selectedRetailer !== null && projectedBalance > creditLimit;

  function addLine() {
    setLines([
      ...lines,
      { product_id: products.length > 0 ? String(products[0].product_id) : "", quantity: 1 },
    ]);
  }

  function removeLine(index: number) {
    setLines(lines.filter((_, i) => i !== index));
  }

  function updateLine(index: number, patch: Partial<DraftLineItem>) {
    setLines(lines.map((line, i) => (i === index ? { ...line, ...patch } : line)));
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || !selectedRetailer) return;
    setError(null);
    setSubmitting(true);

    try {
      const validItems = lines
        .filter((l) => l.product_id && l.quantity > 0)
        .map((l) => ({
          product_id: Number(l.product_id),
          quantity: Number(l.quantity),
        }));

      if (validItems.length === 0) {
        throw new Error("Add at least one valid product line item.");
      }

      await createOrder(token, {
        retailer_id: selectedRetailer.retailer_id,
        items: validItems,
        confirm_immediately: confirmImmediately,
      });

      setLines([
        { product_id: products.length > 0 ? String(products[0].product_id) : "", quantity: 1 },
      ]);
      await onOrderCreated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create order.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">Create Order</h3>
          <p className="text-sm text-slate-600">
            Live stock checks and credit limit validation are enforced on submission.
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
          {error}
        </div>
      )}

      <div>
        <label className="block text-sm font-medium text-slate-700">Retailer</label>
        <select
          required
          value={retailerId}
          onChange={(e) => setRetailerId(e.target.value)}
          disabled={retailers.length === 0}
          className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
        >
          {retailers.length === 0 ? (
            <option value="">No available retailers</option>
          ) : (
            retailers.map((r) => (
              <option key={r.retailer_id} value={r.retailer_id}>
                {r.business_name} — Limit: ₹{Number(r.credit_limit).toLocaleString()} | Balance: ₹
                {Number(r.current_balance).toLocaleString()}
              </option>
            ))
          )}
        </select>

        {selectedRetailer && (
          <div className="mt-2 grid grid-cols-1 gap-2 rounded-lg bg-slate-50 p-3 text-xs sm:grid-cols-3">
            <div>
              <span className="text-slate-500">Credit Limit:</span>{" "}
              <span className="font-semibold text-slate-900">
                ₹{creditLimit.toLocaleString()}
              </span>
            </div>
            <div>
              <span className="text-slate-500">Current Balance:</span>{" "}
              <span className="font-semibold text-slate-900">
                ₹{currentBalance.toLocaleString()}
              </span>
            </div>
            <div>
              <span className="text-slate-500">Available Credit:</span>{" "}
              <span className="font-semibold text-emerald-700">
                ₹{availableCredit.toLocaleString()}
              </span>
            </div>
          </div>
        )}
      </div>

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium text-slate-700">Line Items</span>
          <button
            type="button"
            onClick={addLine}
            disabled={products.length === 0}
            className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            + Add Item
          </button>
        </div>

        {lines.map((line, index) => {
          const product = productMap.get(line.product_id);
          const qty = Math.max(0, Number(line.quantity) || 0);
          const subtotal = product ? Number(product.unit_price) * qty : 0;
          const insufficient = product ? qty > product.stock_quantity : false;

          return (
            <div
              key={index}
              className="grid grid-cols-1 items-center gap-3 rounded-lg border border-slate-200 p-3 sm:grid-cols-12"
            >
              <div className="sm:col-span-6">
                <select
                  required
                  value={line.product_id}
                  onChange={(e) => updateLine(index, { product_id: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
                >
                  {products.map((p) => (
                    <option key={p.product_id} value={p.product_id}>
                      {p.sku} — {p.name} (₹{Number(p.unit_price).toLocaleString()} | Stock:{" "}
                      {p.stock_quantity})
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-2">
                <input
                  type="number"
                  required
                  min={1}
                  value={line.quantity}
                  onChange={(e) => updateLine(index, { quantity: Number(e.target.value) })}
                  className={`w-full rounded-lg border px-3 py-2 text-sm outline-none ${
                    insufficient
                      ? "border-red-400 bg-red-50 text-red-900"
                      : "border-slate-300 text-slate-900 focus:border-slate-900"
                  }`}
                />
                {insufficient && product && (
                  <p className="mt-1 text-[11px] font-medium text-red-600">
                    Max stock: {product.stock_quantity}
                  </p>
                )}
              </div>

              <div className="text-right text-sm font-semibold text-slate-900 sm:col-span-3">
                ₹{subtotal.toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </div>

              <div className="text-right sm:col-span-1">
                {lines.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeLine(index)}
                    className="text-xs font-medium text-red-600 hover:underline"
                  >
                    Remove
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {exceedsCreditLimit && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <strong>Credit Limit Warning:</strong> Projected balance (₹
          {projectedBalance.toLocaleString()}) exceeds {selectedRetailer?.business_name}&apos;s
          credit limit (₹{creditLimit.toLocaleString()}). The server will reject this order.
        </div>
      )}

      {hasStockIssue && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
          One or more line items exceed available product stock.
        </div>
      )}

      <div className="flex flex-col gap-4 border-t border-slate-200 pt-4 sm:flex-row sm:items-center sm:justify-between">
        <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium text-slate-700">
          <input
            type="checkbox"
            checked={confirmImmediately}
            onChange={(e) => setConfirmImmediately(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-slate-900"
          />
          Confirm order immediately (deducts stock &amp; updates retailer balance)
        </label>

        <div className="flex items-center gap-4">
          <div className="text-right">
            <p className="text-xs text-slate-500">Order Total</p>
            <p className="text-lg font-bold text-slate-900">
              ₹{orderTotal.toLocaleString(undefined, { minimumFractionDigits: 2 })}
            </p>
          </div>

          <button
            type="submit"
            disabled={submitting || retailers.length === 0 || products.length === 0}
            className="rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:opacity-60"
          >
            {submitting
              ? "Submitting..."
              : confirmImmediately
                ? "Place & Confirm Order"
                : "Save as Pending"}
          </button>
        </div>
      </div>
    </form>
  );
}
