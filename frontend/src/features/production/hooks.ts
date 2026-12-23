"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/services/apiClient";
import type { PaginatedResponse } from "@/types/api";
import type { ProductionLine, Workstation } from "./types";

export const productionLinesQueryKey = (siteId: string | null) => ["production", "lines", siteId] as const;
export const workstationsQueryKey = (siteId: string | null) => ["production", "workstations", siteId] as const;

/**
 * GET /api/v1/production/lines/?site_id=<id>. Disabled while no site is selected.
 * The endpoint uses page-number pagination (PAGE_SIZE 50); this hook reads the first page.
 */
export function useProductionLines(siteId: string | null) {
  return useQuery({
    queryKey: productionLinesQueryKey(siteId),
    queryFn: ({ signal }) =>
      apiClient.get<PaginatedResponse<ProductionLine>>("production/lines/", {
        query: { site_id: siteId ?? undefined },
        signal,
      }),
    select: (page) => page.results,
    enabled: siteId !== null,
  });
}

/**
 * GET /api/v1/production/workstations/?site_id=<id>, ordered by line then sequence by the backend.
 * Disabled while no site is selected. Reads the first page only (PAGE_SIZE 50).
 */
export function useWorkstations(siteId: string | null) {
  return useQuery({
    queryKey: workstationsQueryKey(siteId),
    queryFn: ({ signal }) =>
      apiClient.get<PaginatedResponse<Workstation>>("production/workstations/", {
        query: { site_id: siteId ?? undefined },
        signal,
      }),
    select: (page) => page.results,
    enabled: siteId !== null,
  });
}
