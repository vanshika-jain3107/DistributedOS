import Link from "next/link";

const ADMIN_CARDS = [
  {
    href: "/admin/dashboard",
    title: "Executive Dashboard",
    description: "KPIs, sales trends, overdue aging, ML payment risk, and stockout alerts.",
  },
  {
    href: "/admin/retailers",
    title: "Retailers",
    description: "Create retailers, assign salespersons, and manage credit limits.",
  },
  {
    href: "/admin/products",
    title: "Products & Stock",
    description: "Manage SKUs, unit prices, inventory counts, and low-stock alerts.",
  },
  {
    href: "/admin/orders",
    title: "Orders & Credit",
    description: "Create orders, enforce credit limits, and manage fulfillment status.",
  },
  {
    href: "/admin/invoices",
    title: "Invoices & Payments",
    description: "View auto-generated invoices, print bills, and record payments.",
  },
  {
    href: "/admin/collections",
    title: "Overdue Collections",
    description: "Track past-due aging buckets (0-30, 31-60, 61-90, 90+ days).",
  },
  {
    href: "/admin/salespersons",
    title: "Salespersons",
    description: "View field representatives, assigned retailer counts, and active status.",
  },
];

export default function AdminHomePage() {
  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-xl font-semibold text-slate-900">Admin Dashboard</h2>
        <p className="mt-1 text-sm text-slate-600">
          Manage core master data for retailers, products, and salespersons.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {ADMIN_CARDS.map((card) => (
          <Link
            key={card.href}
            href={card.href}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-slate-400"
          >
            <h3 className="text-base font-semibold text-slate-900">{card.title}</h3>
            <p className="mt-1 text-sm text-slate-600">{card.description}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
