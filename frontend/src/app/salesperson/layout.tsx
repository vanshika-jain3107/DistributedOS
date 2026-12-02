import { ProtectedShell } from "@/components/ProtectedShell";

export default function SalespersonLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ProtectedShell allowedRole="SALESPERSON" title="Salesperson Workspace">
      {children}
    </ProtectedShell>
  );
}
