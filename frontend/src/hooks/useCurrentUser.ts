"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/services/apiClient";
import type { User } from "@/types/user";

export const currentUserQueryKey = ["users", "me"] as const;

/** GET /api/v1/users/me/ (Requirement 1.1). */
export function useCurrentUser() {
  return useQuery({
    queryKey: currentUserQueryKey,
    queryFn: ({ signal }) => apiClient.get<User>("users/me/", { signal }),
  });
}
