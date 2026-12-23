"use client";

import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { KpiTile } from "@/components/common/KpiTile";
import { LoadingState } from "@/components/common/LoadingState";
import { useSelectedSite } from "@/hooks/useSelectedSite";
import { useSites } from "@/hooks/useSites";
import { ApiError } from "@/services/apiClient";
import { DEMO_KPIS } from "./demoKpis";

/** Selected site and eight KPI_Tiles (Requirements 8.1 to 8.6). */
export function DashboardView() {
  const sites = useSites();
  const { selectedSite } = useSelectedSite(sites.data);

  if (sites.isPending) return <LoadingState label="Loading dashboard…" />;
  if (sites.isError) return <ErrorState error={sites.error instanceof ApiError ? sites.error : undefined} />;
  if (sites.data.length === 0 || selectedSite === null) {
    return <EmptyState message="You don't have access to any sites. Contact an administrator." />;
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Dashboard: {selectedSite.name}</h1>
      <h2 className="text-lg font-medium">Key measures</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {DEMO_KPIS.map((kpi) => (
          <KpiTile key={kpi.label} label={kpi.label} value={kpi.value} unit={kpi.unit} source={kpi.source} />
        ))}
      </div>
    </div>
  );
}
