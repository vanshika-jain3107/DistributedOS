"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  fetchOrders,
  fetchProducts,
  fetchRetailers,
  updateOrderStatus,
} from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Order, OrderStatus, Product, Retailer } from "@/lib/types";
import { OrderBuilder } from "./OrderBuilder";

interface OrdersManagerProps {
  mode: "ADMIN" | "SALESPERSON";
}

const STATUS_BADGE: Record<OrderStatus, string> = {
  PENDING: "bg-amber-100 text-amber-800",
  CONFIRMED: "bg-blue-100 text-blue-800",
  DISPATCHED: "bg-indigo-100 text-indigo-800",
  DELIVERED: "bg-emerald-100 text-emerald-800",
  CANCELLED: "bg-slate-200 text-slate-700",
};

export function OrdersManager({ mode }: OrdersManagerProps) {
  const { token } = useAuth();
  const isAdmin = mode === "ADMIN";

  const [orders, setOrders] = useState<Order[]>([]);
  const [retailers, setRetailers] = useState<Retailer[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [statusFilter, setStatusFilter] = useState<OrderStatus | "">("");
  const [showBuilder, setShowBuilder] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [ordersData, retailersData, productsData] = await Promise.all([
        fetchOrders(token, statusFilter || undefined),
        fetchRetailers(token),
        fetchProducts(token),
      ]);
      setOrders(ordersData);
      setRetailers(retailersData);
      setProducts(productsData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load orders.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadAll();
    });
  }, [loadAll]);

  async function handleStatusChange(orderId: number, nextStatus: OrderStatus) {
    if (!token) return;
    setError(null);
    try {
      await updateOrderStatus(token, orderId, nextStatus);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update order status.");
    }
  }

  function getAllowedNextActions(order: Order): OrderStatus[] {
    if (order.status === "PENDING") {
      return ["CONFIRMED", "CANCELLED"];
    }
    if (order.status === "CONFIRMED") {
      return isAdmin ? ["DISPATCHED", "CANCELLED"] : ["CANCELLED"];
    }
    if (order.status === "DISPATCHED" && isAdmin) {
      return ["DELIVERED"];
    }
    return [];
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            {isAdmin ? "All Orders" : "My Orders"}
          </h2>
          <p className="text-sm text-slate-600">
            Create orders with real-time stock and credit limit enforcement, and manage fulfillment status.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowBuilder(!showBuilder)}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
        >
          {showBuilder ? "Hide Order Builder" : "+ New Order"}
        </button>
      </div>

      {showBuilder && (
        <OrderBuilder
          retailers={retailers}
          products={products}
          onOrderCreated={loadAll}
        />
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="flex items-center justify-between">
        <h3 className="text-base font-semibold text-slate-900">Order History</h3>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as OrderStatus | "")}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 outline-none focus:border-slate-900"
        >
          <option value="">All Statuses</option>
          <option value="PENDING">PENDING</option>
          <option value="CONFIRMED">CONFIRMED</option>
          <option value="DISPATCHED">DISPATCHED</option>
          <option value="DELIVERED">DELIVERED</option>
          <option value="CANCELLED">CANCELLED</option>
        </select>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Order #</th>
                <th className="px-4 py-3">Retailer</th>
                <th className="px-4 py-3">Items</th>
                <th className="px-4 py-3 text-right">Total</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    Loading orders...
                  </td>
                </tr>
              ) : orders.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No orders found.
                  </td>
                </tr>
              ) : (
                orders.map((order) => {
                  const nextActions = getAllowedNextActions(order);
                  return (
                    <tr key={order.order_id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-700">
                        #{order.order_id}
                        <p className="font-sans font-normal text-slate-500">
                          {new Date(order.order_date).toLocaleDateString()}
                        </p>
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-900">
                        {order.retailer_name ?? `Retailer #${order.retailer_id}`}
                        {isAdmin && order.salesperson_name && (
                          <p className="text-xs font-normal text-slate-500">
                            Rep: {order.salesperson_name}
                          </p>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {order.items.map((item) => (
                          <div key={item.item_id}>
                            {item.product_name ?? item.product_sku ?? `SKU #${item.product_id}`} ×{" "}
                            {item.quantity}
                          </div>
                        ))}
                      </td>
                      <td className="px-4 py-3 text-right font-semibold text-slate-900">
                        ₹{Number(order.total_amount).toLocaleString()}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_BADGE[order.status]}`}
                        >
                          {order.status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex flex-wrap justify-end gap-1.5">
                          {nextActions.map((nextStatus) => (
                            <button
                              key={nextStatus}
                              type="button"
                              onClick={() => void handleStatusChange(order.order_id, nextStatus)}
                              className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                            >
                              Mark {nextStatus}
                            </button>
                          ))}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
