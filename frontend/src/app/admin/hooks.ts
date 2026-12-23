"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/services/apiClient";
import type { PaginatedResponse } from "@/types/api";
import type { AdminUser } from "./types";

export const adminUsersQueryKey = ["admin", "users"] as const;

/**
 * GET /api/v1/users/. The backend limits the list to users with a role at a Site where the
 * caller is Administrator and answers 403 otherwise. The endpoint uses page-number pagination
 * (PAGE_SIZE 50); this hook reads the first page only.
 */
export function useAdminUsers() {
  return useQuery({
    queryKey: adminUsersQueryKey,
    queryFn: ({ signal }) => apiClient.get<PaginatedResponse<AdminUser>>("users/", { signal }),
    select: (page) => page.results,
    retry: false,
  });
}
