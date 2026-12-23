"use client";

import { useEffect } from "react";
import { useSelectedSiteStore } from "@/stores/selectedSiteStore";
import type { Site } from "@/types/site";

/** The site to select for a loaded site list: keep a valid selection, else the first site, else null. */
export function resolveSelectedSiteId(sites: Site[], selectedSiteId: string | null): string | null {
  if (selectedSiteId !== null && sites.some((site) => site.id === selectedSiteId)) return selectedSiteId;
  return sites.length > 0 ? sites[0].id : null;
}

/**
 * Keeps the selected site valid once the site list has loaded (Requirement 8.6).
 * Pass `undefined` while sites are loading; the selection is left unchanged until then.
 */
export function useSelectedSite(sites: Site[] | undefined) {
  const selectedSiteId = useSelectedSiteStore((state) => state.selectedSiteId);
  const setSelectedSiteId = useSelectedSiteStore((state) => state.setSelectedSiteId);

  const resolvedId = sites === undefined ? selectedSiteId : resolveSelectedSiteId(sites, selectedSiteId);

  useEffect(() => {
    if (sites !== undefined && resolvedId !== selectedSiteId) setSelectedSiteId(resolvedId);
  }, [sites, resolvedId, selectedSiteId, setSelectedSiteId]);

  const selectedSite = sites?.find((site) => site.id === resolvedId) ?? null;
  return { selectedSiteId: resolvedId, selectedSite, setSelectedSiteId };
}
