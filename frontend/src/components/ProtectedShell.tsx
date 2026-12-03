"use client";

import React, { useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { getRoleDashboardPath, useAuth } from "@/lib/auth-context";
import type { UserRole } from "@/lib/types";

interface ProtectedShellProps {
  allowedRole: UserRole;
  title: string;
  children: React.ReactNode;
}

const ADMIN_NAV = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/dashboard", label: "Dashboard" },
  { href: "/admin/retailers", label: "Retailers" },
  { href: "/admin/products", label: "Products" },
  { href: "/admin/orders", label: "Orders" },
  { href: "/admin/invoices", label: "Invoices" },
  { href: "/admin/collections", label: "Collections" },
  { href: "/admin/salespersons", label: "Salespersons" },
];

const SALESPERSON_NAV = [
  { href: "/salesperson", label: "Overview" },
  { href: "/salesperson/retailers", label: "My Retailers" },
  { href: "/salesperson/products", label: "Products" },
  { href: "/salesperson/orders", label: "Orders" },
  { href: "/salesperson/invoices", label: "Invoices" },
  { href: "/salesperson/collections", label: "Collections" },
  { href: "/salesperson/activities", label: "Activities" },
];

export function ProtectedShell({ allowedRole, title, children }: ProtectedShellProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, isLoading, logout } = useAuth();

  useEffect(() => {
    if (isLoading) return;
    if (!user) {
      router.replace("/login");
      return;
    }
    if (user.role !== allowedRole) {
      router.replace(getRoleDashboardPath(user.role));
    }
  }, [allowedRole, isLoading, router, user]);

  if (isLoading || !user || user.role !== allowedRole) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <p className="text-sm font-medium text-slate-600">Verifying session...</p>
      </div>
    );
  }

  const navItems = allowedRole === "ADMIN" ? ADMIN_NAV : SALESPERSON_NAV;

  return (
    <div className="min-h-screen bg-slate-50 print:bg-white">
      <header className="border-b border-slate-200 bg-white print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-3">
              <span className="rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-semibold tracking-wide text-white">
                DistributorOS
              </span>
              <h1 className="text-lg font-semibold text-slate-900">{title}</h1>
            </div>

            <nav className="hidden items-center gap-1 md:flex">
              {navItems.map((item) => {
                const isActive = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                      isActive
                        ? "bg-slate-900 text-white"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right">
              <p className="text-sm font-medium text-slate-900">{user.name}</p>
              <p className="text-xs font-medium text-slate-500">{user.role}</p>
            </div>
            <button
              type="button"
              onClick={() => {
                logout();
                router.replace("/login");
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
    </div>
  );
}
