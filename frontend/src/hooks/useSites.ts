"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/services/apiClient";
import type { PaginatedResponse } from "@/types/api";
import type { Site } from "@/types/site";

export const sitesQueryKey = ["sites"] as const;

/**
 * GET /api/v1/sites/: the caller's Accessible_Sites (Requirement 3.1).
 * The endpoint uses DRF page-number pagination (PAGE_SIZE 50); this hook reads the first page.
 */
export function useSites() {
  return useQuery({
    queryKey: sitesQueryKey,
    queryFn: ({ signal }) => apiClient.get<PaginatedResponse<Site>>("sites/", { signal }),
    select: (page) => page.results,
  });
}
