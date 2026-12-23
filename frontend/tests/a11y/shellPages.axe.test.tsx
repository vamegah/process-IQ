import { act, cleanup, render } from "@testing-library/react";
import type { ReactElement } from "react";
import { axe } from "vitest-axe";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AdminView } from "@/app/admin/AdminView";
import { DashboardView } from "@/app/dashboard/DashboardView";
import { LoginForm } from "@/app/login/LoginForm";
import { AppShell } from "@/components/layout/AppShell";
import { ProductionView } from "@/features/production/ProductionView";
import { ApiError } from "@/services/apiClient";
import { useSelectedSiteStore } from "@/stores/selectedSiteStore";

const nav = vi.hoisted(() => ({ pathname: "/dashboard" }));
vi.mock("next/navigation", () => ({ usePathname: () => nav.pathname }));
vi.mock("@/app/login/actions", () => ({ loginAction: vi.fn() }));

const state = vi.hoisted(() => ({
  sites: {} as Record<string, unknown>,
  lines: {} as Record<string, unknown>,
  workstations: {} as Record<string, unknown>,
  users: {} as Record<string, unknown>,
}));
vi.mock("@/hooks/useSites", () => ({ useSites: () => state.sites }));
vi.mock("@/features/production/hooks", () => ({
  useProductionLines: () => state.lines,
  useWorkstations: () => state.workstations,
}));
vi.mock("@/app/admin/hooks", () => ({ useAdminUsers: () => state.users }));

const SITE = {
  id: "s1", name: "Alpha", location: "", timezone: "America/New_York",
  organization_id: "o", organization_name: "O",
};
const LINE = {
  id: "l1", site_id: "s1", department_id: "d1", name: "Line One", status: "active",
  created_at: "2024-01-15T19:00:00Z", updated_at: "2024-07-15T16:30:00Z",
};
const WS = {
  id: "w1", production_line_id: "l1", site_id: "s1", name: "Press A", sequence: 1, status: "active",
  created_at: "2024-01-15T19:00:00Z", updated_at: "2024-01-15T19:00:00Z",
};
const USERS = [
  { id: "u1", email: "a@x.com", full_name: "Ann Admin", is_active: true },
  { id: "u2", email: "b@x.com", full_name: "Bob Off", is_active: false },
];
const apiError = (status: number, message: string) =>
  new ApiError({ status, code: "x", message, details: {}, requestId: null });
const ok = (data: unknown) => ({ isPending: false, isError: false, data });
const pending = { isPending: true, isError: false, data: undefined };
const failed = (status: number, message: string) => ({
  isPending: false, isError: true, data: undefined, error: apiError(status, message),
});

// jsdom does not compute layout or styles, so axe reports `color-contrast` as
// inapplicable/incomplete here. It is NOT disabled; it must be checked in a real browser.
const AXE_OPTIONS = {
  runOnly: { type: "tag" as const, values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
};

async function expectNoViolations(path: string, ui: ReactElement) {
  nav.pathname = path;
  const { container } = render(<AppShell>{ui}</AppShell>);
  expect(await axe(container, AXE_OPTIONS)).toHaveNoViolations();
  cleanup();
}

beforeEach(() => {
  state.sites = ok([SITE]);
  state.lines = ok([LINE]);
  state.workstations = ok([WS]);
  state.users = ok(USERS);
  act(() => useSelectedSiteStore.setState({ selectedSiteId: null }));
});
afterEach(() => cleanup());

describe("test_shell_pages_axe", () => {
  it("/login has no WCAG 2.1 AA violations (no shell, as in production)", async () => {
    nav.pathname = "/login";
    const { container } = render(
      <main>
        <h1>Sign in to UCT ProcessIQ</h1>
        <LoginForm />
      </main>,
    );
    expect(await axe(container, AXE_OPTIONS)).toHaveNoViolations();
  });

  it("/dashboard has no WCAG 2.1 AA violations", async () => {
    await expectNoViolations("/dashboard", <DashboardView />);
  });

  it("/production has no WCAG 2.1 AA violations", async () => {
    await expectNoViolations("/production", <ProductionView />);
  });

  it("/admin has no WCAG 2.1 AA violations", async () => {
    await expectNoViolations("/admin", <AdminView />);
  });

  it.each([
    ["dashboard loading", "/dashboard", <DashboardView key="d" />, { sites: pending }],
    ["dashboard error", "/dashboard", <DashboardView key="d" />, { sites: failed(500, "Sites could not be loaded.") }],
    ["dashboard empty", "/dashboard", <DashboardView key="d" />, { sites: ok([]) }],
    ["production loading", "/production", <ProductionView key="p" />, { lines: pending }],
    ["production 403", "/production", <ProductionView key="p" />, { workstations: failed(403, "Denied.") }],
    ["production error", "/production", <ProductionView key="p" />, { lines: failed(500, "Server broke.") }],
    ["production empty", "/production", <ProductionView key="p" />, { lines: ok([]), workstations: ok([]) }],
    ["admin loading", "/admin", <AdminView key="a" />, { users: pending }],
    ["admin 403", "/admin", <AdminView key="a" />, { users: failed(403, "Denied.") }],
    ["admin empty", "/admin", <AdminView key="a" />, { users: ok([]) }],
  ] as [string, string, ReactElement, Partial<typeof state>][])(
    "%s state has no violations",
    async (_name, path, ui, override) => {
      Object.assign(state, override);
      await expectNoViolations(path, ui);
    },
  );
});
