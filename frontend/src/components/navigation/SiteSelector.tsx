"use client";

import { useSites } from "@/hooks/useSites";
import { useSelectedSite } from "@/hooks/useSelectedSite";

/** Native select bound to the selected-site store (Requirements 8.6, 9.8). */
export function SiteSelector() {
  const sitesQuery = useSites();
  const { selectedSiteId, setSelectedSiteId } = useSelectedSite(sitesQuery.data);

  if (sitesQuery.isPending) return <p>Loading sites…</p>;
  if (sitesQuery.isError) return <p role="alert">Sites could not be loaded.</p>;
  if (sitesQuery.data.length === 0) return <p>No accessible sites.</p>;

  return (
    <div className="flex items-center gap-2">
      <label htmlFor="site-selector">Site</label>
      <select
        id="site-selector"
        className="rounded border px-2 py-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
        value={selectedSiteId ?? ""}
        onChange={(event) => setSelectedSiteId(event.target.value)}
      >
        {sitesQuery.data.map((site) => (
          <option key={site.id} value={site.id}>
            {site.name}
          </option>
        ))}
      </select>
    </div>
  );
}
