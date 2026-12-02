export default function SalespersonHomePage() {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-xl font-semibold text-slate-900">Salesperson Workspace</h2>
      <p className="mt-2 text-sm text-slate-600">
        Role-based access verified for <span className="font-semibold">SALESPERSON</span>.
        Assigned retailers, order creation, and visit activity logging will be added in Phases 2–4.
      </p>
    </div>
  );
}
