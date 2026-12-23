import { act, cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ProductionView } from "@/features/production/ProductionView";
import { ApiError } from "@/services/apiClient";
import { useSelectedSiteStore } from "@/stores/selectedSiteStore";

const state = vi.hoisted(() => ({
  sites: {} as Record<string, unknown>,
  lines: {} as Record<string, unknown>,
  workstations: {} as Record<string, unknown>,
}));
vi.mock("@/hooks/useSites", () => ({ useSites: () => state.sites }));
vi.mock("@/features/production/hooks", () => ({
  useProductionLines: () => state.lines,
  useWorkstations: () => state.workstations,
}));

const SITE = {
  id: "s1", name: "Alpha", location: "", timezone: "America/New_York",
  organization_id: "o", organization_name: "O",
};
// 2024-01-15T19:00:00Z is 14:00 EST (UTC-5); 2024-07-15T16:30:00Z is 12:30 EDT (UTC-4).
const LINE = {
  id: "l1", site_id: "s1", department_id: "d1", name: "Line One", status: "active",
  created_at: "2024-01-15T19:00:00Z", updated_at: "2024-07-15T16:30:00Z",
};
const WS = {
  id: "w1", production_line_id: "l1", site_id: "s1", name: "Press A", sequence: 1, status: "active",
  created_at: "2024-01-15T19:00:00Z", updated_at: "2024-01-15T19:00:00Z",
};
const apiError = (status: number, message: string) =>
  new ApiError({ status, code: "x", message, details: {}, requestId: null });
const ok = (data: unknown) => ({ isPending: false, isError: false, data });

beforeEach(() => {
  state.sites = ok([SITE]);
  state.lines = ok([LINE]);
  state.workstations = ok([WS]);
  act(() => useSelectedSiteStore.setState({ selectedSiteId: null }));
});
afterEach(() => cleanup());

describe("Production", () => {
  it("test_production_empty_state", () => {
    state.lines = ok([]);
    state.workstations = ok([]);
    render(<ProductionView />);
    expect(screen.getByText(/no production lines/i)).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("shows a loading state", () => {
    state.lines = { isPending: true, isError: false, data: undefined };
    render(<ProductionView />);
    expect(screen.getByRole("status")).toHaveTextContent(/loading/i);
  });

  it("shows a generic error", () => {
    state.lines = { isPending: false, isError: true, data: undefined, error: apiError(500, "Server broke.") };
    render(<ProductionView />);
    expect(screen.getByRole("alert")).toHaveTextContent("Server broke.");
  });

  it("shows the not-authorized message on 403", () => {
    state.workstations = { isPending: false, isError: true, data: undefined, error: apiError(403, "Denied.") };
    render(<ProductionView />);
    expect(screen.getByRole("alert")).toHaveTextContent("You are not authorized for this site.");
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("renders lines and workstations with site-timezone timestamps", () => {
    render(<ProductionView />);
    const lines = screen.getByRole("table", { name: "Production lines" });
    expect(within(lines).getByText("Line One")).toBeInTheDocument();
    expect(within(lines).getByText("01/15/2024, 14:00 EST")).toBeInTheDocument();
    expect(within(lines).getByText("07/15/2024, 12:30 EDT")).toBeInTheDocument();
    const ws = screen.getByRole("table", { name: "Workstations" });
    expect(within(ws).getByText("Press A")).toBeInTheDocument();
    expect(within(ws).getByText("Line One")).toBeInTheDocument();
    expect(within(ws).getAllByText("01/15/2024, 14:00 EST")).toHaveLength(2);
  });

  it("shows an empty state when no site is available", () => {
    state.sites = ok([]);
    render(<ProductionView />);
    expect(screen.getByText(/don't have access to any sites/i)).toBeInTheDocument();
  });
});
