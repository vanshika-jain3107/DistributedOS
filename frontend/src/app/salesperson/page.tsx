import Link from "next/link";

const SALESPERSON_CARDS = [
  {
    href: "/salesperson/retailers",
    title: "My Retailers",
    description: "View retailers assigned to you along with credit limits and balances.",
  },
  {
    href: "/salesperson/products",
    title: "Product Catalog",
    description: "Check SKU unit prices, available stock, and low-stock indicators.",
  },
  {
    href: "/salesperson/orders",
    title: "Orders",
    description: "Place orders for assigned retailers with live stock and credit checks.",
  },
  {
    href: "/salesperson/invoices",
    title: "Invoices & Payments",
    description: "View invoices and record partial or full payments.",
  },
  {
    href: "/salesperson/collections",
    title: "Overdue Collections",
    description: "Follow up on overdue invoices for your assigned retailers.",
  },
  {
    href: "/salesperson/activities",
    title: "Visit Activities",
    description: "Log store visits, notes, and outcomes for your assigned retailers.",
  },
];

export default function SalespersonHomePage() {
  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-xl font-semibold text-slate-900">Salesperson Workspace</h2>
        <p className="mt-1 text-sm text-slate-600">
          Access your assigned retailers, browse product stock, and log field visits.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {SALESPERSON_CARDS.map((card) => (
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
