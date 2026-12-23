"use client";

import type { ReactNode } from "react";
import { usePathname } from "next/navigation";
import { MainNavigation } from "@/components/navigation/MainNavigation";
import { SiteSelector } from "@/components/navigation/SiteSelector";

/** Navigation and site selector around the page. Public /login renders without the shell. */
export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  if (pathname === "/login" || pathname.startsWith("/login/")) return <>{children}</>;

  return (
    <>
      <header className="flex flex-wrap items-center justify-between gap-4 border-b px-4 py-2">
        <MainNavigation />
        <SiteSelector />
      </header>
      <main className="flex-1 p-4">{children}</main>
    </>
  );
}
