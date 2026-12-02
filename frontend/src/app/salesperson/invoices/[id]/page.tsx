"use client";

import { useParams } from "next/navigation";
import { InvoiceDetailView } from "@/components/InvoiceDetailView";

export default function SalespersonInvoiceDetailPage() {
  const params = useParams<{ id: string }>();
  const invoiceId = Number(params.id);
  return <InvoiceDetailView invoiceId={invoiceId} backHref="/salesperson/invoices" />;
}
