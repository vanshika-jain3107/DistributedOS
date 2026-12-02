export default function AdminHomePage() {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-xl font-semibold text-slate-900">Admin Dashboard</h2>
      <p className="mt-2 text-sm text-slate-600">
        Role-based access verified for <span className="font-semibold">ADMIN</span>.
        Master data, order engine, billing, and analytics modules will be added in Phases 2–6.
      </p>
    </div>
  );
}
