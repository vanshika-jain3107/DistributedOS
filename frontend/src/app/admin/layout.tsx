import { ProtectedShell } from "@/components/ProtectedShell";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <ProtectedShell allowedRole="ADMIN" title="Admin Console">
      {children}
    </ProtectedShell>
  );
}
