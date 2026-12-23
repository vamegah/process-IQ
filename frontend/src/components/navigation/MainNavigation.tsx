"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const ENTRIES = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/production", label: "Production" },
  { href: "/admin", label: "Admin" },
] as const;

/** Primary navigation. Native links; the active one carries aria-current="page" (Requirement 9.8). */
export function MainNavigation() {
  const pathname = usePathname();
  return (
    <nav aria-label="Primary">
      <ul className="flex gap-4">
        {ENTRIES.map(({ href, label }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`);
          return (
            <li key={href}>
              <Link
                href={href}
                aria-current={active ? "page" : undefined}
                className={`rounded px-2 py-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${active ? "font-semibold underline" : ""}`}
              >
                {label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
