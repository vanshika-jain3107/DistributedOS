"use client";

import React, { useCallback, useEffect, useState } from "react";
import { createActivity, fetchActivities, fetchRetailers } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Retailer, SalesActivity } from "@/lib/types";

const OUTCOME_OPTIONS = [
  "Order Placed",
  "Payment Collected",
  "Follow-up Needed",
  "No Stock Needed",
  "Retailer Unavailable",
];

export function ActivityLogger() {
  const { token } = useAuth();
  const [retailers, setRetailers] = useState<Retailer[]>([]);
  const [activities, setActivities] = useState<SalesActivity[]>([]);
  const [retailerId, setRetailerId] = useState<string>("");
  const [outcome, setOutcome] = useState<string>(OUTCOME_OPTIONS[0]);
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [retailerList, activityList] = await Promise.all([
        fetchRetailers(token),
        fetchActivities(token),
      ]);
      setRetailers(retailerList);
      setActivities(activityList);
      if (retailerList.length > 0 && !retailerId) {
        setRetailerId(String(retailerList[0].retailer_id));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load visit activities.");
    } finally {
      setLoading(false);
    }
  }, [retailerId, token]);

  useEffect(() => {
    queueMicrotask(() => {
      void loadData();
    });
  }, [loadData]);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || !retailerId) return;
    setSubmitting(true);
    setError(null);

    try {
      await createActivity(token, {
        retailer_id: Number(retailerId),
        outcome,
        notes,
      });
      setNotes("");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to log visit activity.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Visit Activity Logger</h2>
        <p className="text-sm text-slate-600">
          Log store visits, discussions, and outcomes for your assigned retailers.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
          {error}
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700">Assigned Retailer</label>
            <select
              required
              value={retailerId}
              onChange={(e) => setRetailerId(e.target.value)}
              disabled={retailers.length === 0}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
            >
              {retailers.length === 0 ? (
                <option value="">No assigned retailers</option>
              ) : (
                retailers.map((r) => (
                  <option key={r.retailer_id} value={r.retailer_id}>
                    {r.business_name} ({r.contact_person})
                  </option>
                ))
              )}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Outcome</label>
            <select
              value={outcome}
              onChange={(e) => setOutcome(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
            >
              {OUTCOME_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">Visit Notes</label>
          <textarea
            required
            rows={3}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Summarize stock check, order interest, or payment follow-up..."
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-900"
          />
        </div>

        <button
          type="submit"
          disabled={submitting || retailers.length === 0}
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:opacity-60"
        >
          {submitting ? "Logging Visit..." : "Log Visit Activity"}
        </button>
      </form>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">Visit Date</th>
                <th className="px-4 py-3">Retailer</th>
                <th className="px-4 py-3">Outcome</th>
                <th className="px-4 py-3">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-slate-500">
                    Loading activities...
                  </td>
                </tr>
              ) : activities.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-slate-500">
                    No visit activities logged yet.
                  </td>
                </tr>
              ) : (
                activities.map((activity) => (
                  <tr key={activity.activity_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-slate-600">
                      {new Date(activity.visit_date).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {activity.retailer_name ?? `Retailer #${activity.retailer_id}`}
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-800">
                        {activity.outcome}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{activity.notes}</td>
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
