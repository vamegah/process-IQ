import { create } from "zustand";

interface SelectedSiteState {
  selectedSiteId: string | null;
  setSelectedSiteId: (siteId: string | null) => void;
}

/** Client-only UI state. The backend still checks site access on every request (Requirement 9.3). */
export const useSelectedSiteStore = create<SelectedSiteState>()((set) => ({
  selectedSiteId: null,
  setSelectedSiteId: (siteId) => set({ selectedSiteId: siteId }),
}));
