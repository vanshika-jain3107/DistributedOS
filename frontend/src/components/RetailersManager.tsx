"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  createRetailer,
  deleteRetailer,
  fetchRetailers,
  fetchSalespersons,
  updateRetailer,
} from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Retailer, RetailerPayload, Salesperson } from "@/lib/types";

interface RetailersManagerProps {
  mode: "ADMIN" | "SALESPERSON";
}

const EMPTY_FORM: RetailerPayload = {
  business_name: "",
  contact_person: "",
  phone: "",
  address: "",
  assigned_salesperson_id: null,
  credit_limit: 50000,
};

export function RetailersManager({ mode }: RetailersManagerProps) {
  const { token } = useAuth();
  const isAdmin = mode === "ADMIN";

  const [retailers, setRetailers] = useState<Retailer[]>([]);
  const [salespersons, setSalespersons] = useState<Salesperson[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState<RetailerPayload>(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [retailersData, salespersonsData] = await Promise.all([
        fetchRetailers(token, search),
        isAdmin ? fetchSalespersons(token) : Promise.resolve([]),
      ]);
      setRetailers(retailersData);
      setSalespersons(salespersonsData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load retailers.");
    } finally {
      setLoading(false);
    }
  }, [isAdmin, search, token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadData();
    });
  }, [loadData]);

  function openCreateModal() {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setModalOpen(true);
  }

  function openEditModal(retailer: Retailer) {
    setEditingId(retailer.retailer_id);
    setForm({
      business_name: retailer.business_name,
      contact_person: retailer.contact_person,
      phone: retailer.phone,
      address: retailer.address,
      assigned_salesperson_id: retailer.assigned_salesperson_id,
      credit_limit: Number(retailer.credit_limit),
    });
    setModalOpen(true);
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || !isAdmin) return;
    setSaving(true);
    setError(null);

    try {
      if (editingId === null) {
        await createRetailer(token, form);
      } else {
        await updateRetailer(token, editingId, form);
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save retailer.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(retailerId: number) {
    if (!token || !isAdmin) return;
    setError(null);
    try {
      await deleteRetailer(token, retailerId);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete retailer.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            {isAdmin ? "Retailers Directory" : "My Assigned Retailers"}
          </h2>
          <p className="text-sm text-slate-600">
            {isAdmin
              ? "Manage retailer accounts, salesperson assignments, and credit limits."
              : "View your assigned retailers and their credit balances (credit limits are read-only)."}
          </p>
        </div>

        {isAdmin && (
          <button
            type="button"
            onClick={openCreateModal}
            className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-800"
          >
            + Add Retailer
          </button>
        )}
      </div>

      <div className="flex items-center gap-3">
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by business name, contact, or phone..."
          className="w-full max-w-md rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
        />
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
                <th className="px-4 py-3">Business Name</th>
                <th className="px-4 py-3">Contact</th>
                <th className="px-4 py-3">Phone</th>
                <th className="px-4 py-3">Salesperson</th>
                <th className="px-4 py-3 text-right">Credit Limit</th>
                <th className="px-4 py-3 text-right">Current Balance</th>
                {isAdmin && <th className="px-4 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={isAdmin ? 7 : 6} className="px-4 py-8 text-center text-slate-500">
                    Loading retailers...
                  </td>
                </tr>
              ) : retailers.length === 0 ? (
                <tr>
                  <td colSpan={isAdmin ? 7 : 6} className="px-4 py-8 text-center text-slate-500">
                    No retailers found.
                  </td>
                </tr>
              ) : (
                retailers.map((retailer) => (
                  <tr key={retailer.retailer_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{retailer.business_name}</p>
                      <p className="text-xs text-slate-500">{retailer.address}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{retailer.contact_person}</td>
                    <td className="px-4 py-3 text-slate-700">{retailer.phone}</td>
                    <td className="px-4 py-3 text-slate-700">
                      {retailer.assigned_salesperson_name ?? (
                        <span className="text-slate-400">Unassigned</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right font-medium text-slate-900">
                      ₹{Number(retailer.credit_limit).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right font-medium text-slate-700">
                      ₹{Number(retailer.current_balance).toLocaleString()}
                    </td>
                    {isAdmin && (
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex gap-2">
                          <button
                            type="button"
                            onClick={() => openEditModal(retailer)}
                            className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleDelete(retailer.retailer_id)}
                            className="rounded-md border border-red-200 px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {isAdmin && modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 px-4">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
            <h3 className="text-lg font-semibold text-slate-900">
              {editingId === null ? "Add Retailer" : "Edit Retailer"}
            </h3>

            <form onSubmit={handleSubmit} className="mt-4 space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700">Business Name</label>
                <input
                  type="text"
                  required
                  value={form.business_name}
                  onChange={(e) => setForm({ ...form, business_name: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-slate-700">Contact Person</label>
                  <input
                    type="text"
                    required
                    value={form.contact_person}
                    onChange={(e) => setForm({ ...form, contact_person: e.target.value })}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Phone</label>
                  <input
                    type="text"
                    required
                    value={form.phone}
                    onChange={(e) => setForm({ ...form, phone: e.target.value })}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700">Address</label>
                <textarea
                  required
                  rows={2}
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-slate-700">
                    Assigned Salesperson
                  </label>
                  <select
                    value={form.assigned_salesperson_id ?? ""}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        assigned_salesperson_id: e.target.value ? Number(e.target.value) : null,
                      })
                    }
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
                  >
                    <option value="">Unassigned</option>
                    {salespersons.map((sp) => (
                      <option key={sp.user_id} value={sp.user_id}>
                        {sp.name} ({sp.email})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-700">
                    Credit Limit (₹)
                  </label>
                  <input
                    type="number"
                    required
                    min={0}
                    step="0.01"
                    value={form.credit_limit}
                    onChange={(e) => setForm({ ...form, credit_limit: Number(e.target.value) })}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
                >
                  {saving ? "Saving..." : "Save Retailer"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
