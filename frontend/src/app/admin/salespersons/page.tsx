"use client";

import React, { useCallback, useEffect, useState } from "react";
import { fetchSalespersons, updateSalesperson } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Salesperson } from "@/lib/types";

export default function AdminSalespersonsPage() {
  const { token } = useAuth();
  const [salespersons, setSalespersons] = useState<Salesperson[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSalespersons = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchSalespersons(token);
      setSalespersons(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load salespersons.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadSalespersons();
    });
  }, [loadSalespersons]);

  async function toggleActive(sp: Salesperson) {
    if (!token) return;
    setError(null);
    try {
      await updateSalesperson(token, sp.user_id, { is_active: !sp.is_active });
      await loadSalespersons();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update salesperson.");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Salespersons</h2>
        <p className="text-sm text-slate-600">
          View registered sales representatives, assigned retailer counts, and account status.
        </p>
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
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3 text-right">Assigned Retailers</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                    Loading salespersons...
                  </td>
                </tr>
              ) : salespersons.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                    No salesperson accounts registered yet.
                  </td>
                </tr>
              ) : (
                salespersons.map((sp) => (
                  <tr key={sp.user_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{sp.name}</td>
                    <td className="px-4 py-3 text-slate-600">{sp.email}</td>
                    <td className="px-4 py-3 text-right font-medium text-slate-900">
                      {sp.assigned_retailer_count}
                    </td>
                    <td className="px-4 py-3">
                      {sp.is_active ? (
                        <span className="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                          Active
                        </span>
                      ) : (
                        <span className="inline-flex rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                          Inactive
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => void toggleActive(sp)}
                        className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        {sp.is_active ? "Deactivate" : "Activate"}
                      </button>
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
