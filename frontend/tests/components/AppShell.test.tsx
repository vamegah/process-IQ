import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppShell } from "@/components/layout/AppShell";
import { useSelectedSiteStore } from "@/stores/selectedSiteStore";

const nav = vi.hoisted(() => ({ pathname: "/dashboard" }));
vi.mock("next/navigation", () => ({ usePathname: () => nav.pathname }));

const sitesState = vi.hoisted(() => ({ value: {} as Record<string, unknown> }));
vi.mock("@/hooks/useSites", () => ({ useSites: () => sitesState.value }));

const SITES = [
  { id: "s1", name: "Alpha", location: "", timezone: "UTC", organization_id: "o", organization_name: "O" },
  { id: "s2", name: "Beta", location: "", timezone: "UTC", organization_id: "o", organization_name: "O" },
];

function renderShell() {
  return render(
    <AppShell>
      <p>page content</p>
    </AppShell>,
  );
}

beforeEach(() => {
  nav.pathname = "/dashboard";
  sitesState.value = { isPending: false, isError: false, data: SITES };
  act(() => useSelectedSiteStore.setState({ selectedSiteId: null }));
});
afterEach(() => cleanup());

describe("AppShell", () => {
  it("test_shell_keyboard_navigation", async () => {
    const user = userEvent.setup();
    renderShell();
    await user.tab();
    expect(screen.getByRole("link", { name: "Dashboard" })).toHaveFocus();
    await user.tab();
    expect(screen.getByRole("link", { name: "Production" })).toHaveFocus();
    await user.tab();
    expect(screen.getByRole("link", { name: "Admin" })).toHaveFocus();
    await user.tab();
    const select = screen.getByRole("combobox", { name: "Site" });
    expect(select).toHaveFocus();
    await user.selectOptions(select, "s2");
    expect(useSelectedSiteStore.getState().selectedSiteId).toBe("s2");
  });

  it("marks only the active link with aria-current", () => {
    nav.pathname = "/production";
    renderShell();
    expect(screen.getByRole("link", { name: "Production" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Dashboard" })).not.toHaveAttribute("aria-current");
  });

  it("renders no shell on /login", () => {
    nav.pathname = "/login";
    renderShell();
    expect(screen.getByText("page content")).toBeInTheDocument();
    expect(screen.queryByRole("navigation")).toBeNull();
    expect(screen.queryByRole("combobox")).toBeNull();
  });

  it("shows loading, error and empty site states", () => {
    sitesState.value = { isPending: true, isError: false, data: undefined };
    const first = renderShell();
    expect(screen.getByText(/loading sites/i)).toBeInTheDocument();
    first.unmount();

    sitesState.value = { isPending: false, isError: true, data: undefined };
    const second = renderShell();
    expect(screen.getByRole("alert")).toHaveTextContent(/could not be loaded/i);
    second.unmount();

    sitesState.value = { isPending: false, isError: false, data: [] };
    renderShell();
    expect(screen.getByText(/no accessible sites/i)).toBeInTheDocument();
  });

  it("lists accessible sites by name", () => {
    renderShell();
    expect(screen.getByRole("option", { name: "Alpha" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "Beta" })).toBeInTheDocument();
  });
});
