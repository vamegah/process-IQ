"use client";

import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useSelectedSite } from "@/hooks/useSelectedSite";
import { useSites } from "@/hooks/useSites";
import { ApiError } from "@/services/apiClient";
import { useProductionLines, useWorkstations } from "./hooks";
import { ProductionLinesTable, WorkstationsTable } from "./ProductionTables";

export const NOT_AUTHORIZED_MESSAGE = "You are not authorized for this site.";

function errorFor(error: unknown): ApiError | string | undefined {
  if (error instanceof ApiError) return error.status === 403 ? NOT_AUTHORIZED_MESSAGE : error;
  return undefined;
}

/** Lines and workstations of the selected site (Requirements 9.4 to 9.7). */
export function ProductionView() {
  const sites = useSites();
  const { selectedSite, selectedSiteId } = useSelectedSite(sites.data);
  const lines = useProductionLines(selectedSiteId);
  const workstations = useWorkstations(selectedSiteId);

  if (sites.isPending) return <LoadingState label="Loading production…" />;
  if (sites.isError) return <ErrorState error={errorFor(sites.error)} />;
  if (sites.data.length === 0 || selectedSite === null) {
    return <EmptyState message="You don't have access to any sites. Contact an administrator." />;
  }
  if (lines.isError) return <ErrorState error={errorFor(lines.error)} />;
  if (workstations.isError) return <ErrorState error={errorFor(workstations.error)} />;
  if (lines.isPending || workstations.isPending) return <LoadingState label="Loading production…" />;
  if (lines.data.length === 0) {
    return <EmptyState message="This site has no production lines yet." />;
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Production: {selectedSite.name}</h1>
      <ProductionLinesTable lines={lines.data} timezone={selectedSite.timezone} />
      {workstations.data.length === 0 ? (
        <EmptyState message="This site has no workstations yet." />
      ) : (
        <WorkstationsTable workstations={workstations.data} lines={lines.data} timezone={selectedSite.timezone} />
      )}
    </div>
  );
}
