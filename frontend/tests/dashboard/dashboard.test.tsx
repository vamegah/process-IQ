import { act, cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DashboardView } from "@/app/dashboard/DashboardView";
import { ApiError } from "@/services/apiClient";
import { useSelectedSiteStore } from "@/stores/selectedSiteStore";

const sitesState = vi.hoisted(() => ({ value: {} as Record<string, unknown> }));
vi.mock("@/hooks/useSites", () => ({ useSites: () => sitesState.value }));

const SITES = [
  { id: "s1", name: "Alpha", location: "", timezone: "UTC", organization_id: "o", organization_name: "O" },
  { id: "s2", name: "Beta", location: "", timezone: "UTC", organization_id: "o", organization_name: "O" },
];
const TILE_NAMES = [
  "First Pass Yield",
  "Open Defects",
  "OEE",
  "Active Improvements",
  "Capacity Utilization",
  "Demand Forecast",
  "Capacity Gap",
  "Remaining Capacity",
];

beforeEach(() => {
  sitesState.value = { isPending: false, isError: false, data: SITES };
  act(() => useSelectedSiteStore.setState({ selectedSiteId: null }));
});
afterEach(() => cleanup());

describe("Dashboard", () => {
  it("test_dashboard_loading_state", () => {
    sitesState.value = { isPending: true, isError: false, data: undefined };
    render(<DashboardView />);
    expect(screen.getByRole("status")).toHaveTextContent(/loading/i);
    expect(screen.queryAllByRole("heading", { level: 3 })).toHaveLength(0);
  });

  it("test_dashboard_eight_tiles", () => {
    render(<DashboardView />);
    const tiles = screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent);
    expect(tiles).toEqual(TILE_NAMES);
  });

  it("test_dashboard_illustrative_label", () => {
    render(<DashboardView />);
    const regions = TILE_NAMES.map((name) => screen.getByRole("region", { name }));
    expect(regions).toHaveLength(8);
    for (const region of regions) {
      expect(within(region).getAllByText("Illustrative data")).toHaveLength(1);
    }
    expect(screen.getAllByText("Illustrative data")).toHaveLength(8);
  });

  it("shows the selected site name", () => {
    render(<DashboardView />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Alpha");
    cleanup();
    act(() => useSelectedSiteStore.setState({ selectedSiteId: "s2" }));
    render(<DashboardView />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Beta");
  });

  it("shows an error state without tiles", () => {
    sitesState.value = {
      isPending: false,
      isError: true,
      data: undefined,
      error: new ApiError({
        status: 500,
        code: "server_error",
        message: "Sites could not be loaded.",
        details: {},
        requestId: null,
      }),
    };
    render(<DashboardView />);
    expect(screen.getByRole("alert")).toHaveTextContent(/could not be loaded/i);
    expect(screen.queryAllByRole("heading", { level: 3 })).toHaveLength(0);
  });

  it("shows an empty state when the user has no sites", () => {
    sitesState.value = { isPending: false, isError: false, data: [] };
    render(<DashboardView />);
    expect(screen.getByText(/don't have access to any sites/i)).toBeInTheDocument();
    expect(screen.queryAllByRole("heading", { level: 3 })).toHaveLength(0);
  });
});
