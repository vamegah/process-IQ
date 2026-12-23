import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { useSelectedSite } from "@/hooks/useSelectedSite";
import { useSelectedSiteStore } from "@/stores/selectedSiteStore";
import type { Site } from "@/types/site";

function site(id: string, name: string): Site {
  return { id, name, location: "", timezone: "UTC", organization_id: "org-1", organization_name: "Org" };
}

const sites = [site("s1", "Alpha"), site("s2", "Beta")];

beforeEach(() => {
  act(() => useSelectedSiteStore.setState({ selectedSiteId: null }));
});

// Unmount hooks from earlier tests so they do not react to store changes in later ones.
afterEach(() => cleanup());

describe("useSelectedSite", () => {
  it("selects the first site when nothing is selected", () => {
    const { result } = renderHook(() => useSelectedSite(sites));
    expect(result.current.selectedSiteId).toBe("s1");
    expect(result.current.selectedSite?.name).toBe("Alpha");
    expect(useSelectedSiteStore.getState().selectedSiteId).toBe("s1");
  });

  it("keeps a selection that is still in the list", () => {
    act(() => useSelectedSiteStore.setState({ selectedSiteId: "s2" }));
    const { result } = renderHook(() => useSelectedSite(sites));
    expect(result.current.selectedSiteId).toBe("s2");
    expect(useSelectedSiteStore.getState().selectedSiteId).toBe("s2");
  });

  it("resets a selection that is no longer in the list", () => {
    act(() => useSelectedSiteStore.setState({ selectedSiteId: "gone" }));
    const { result } = renderHook(() => useSelectedSite(sites));
    expect(result.current.selectedSiteId).toBe("s1");
    expect(useSelectedSiteStore.getState().selectedSiteId).toBe("s1");
  });

  it("selects null for an empty list", () => {
    act(() => useSelectedSiteStore.setState({ selectedSiteId: "s1" }));
    const { result } = renderHook(() => useSelectedSite([]));
    expect(result.current.selectedSiteId).toBeNull();
    expect(result.current.selectedSite).toBeNull();
    expect(useSelectedSiteStore.getState().selectedSiteId).toBeNull();
  });

  it("leaves the selection unchanged while sites are loading", () => {
    act(() => useSelectedSiteStore.setState({ selectedSiteId: "s2" }));
    const { result } = renderHook(() => useSelectedSite(undefined));
    expect(result.current.selectedSiteId).toBe("s2");
    expect(useSelectedSiteStore.getState().selectedSiteId).toBe("s2");
  });

  it("lets the user change the selection", () => {
    const { result } = renderHook(() => useSelectedSite(sites));
    act(() => result.current.setSelectedSiteId("s2"));
    expect(result.current.selectedSiteId).toBe("s2");
  });
});
