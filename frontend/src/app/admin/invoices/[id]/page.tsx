"use client";

import { useParams } from "next/navigation";
import { InvoiceDetailView } from "@/components/InvoiceDetailView";

export default function AdminInvoiceDetailPage() {
  const params = useParams<{ id: string }>();
  const invoiceId = Number(params.id);
  return <InvoiceDetailView invoiceId={invoiceId} backHref="/admin/invoices" />;
}
