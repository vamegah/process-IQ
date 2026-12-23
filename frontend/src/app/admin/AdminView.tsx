"use client";

import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { ApiError } from "@/services/apiClient";
import { useAdminUsers } from "./hooks";

export const NOT_AUTHORIZED_MESSAGE = "You are not authorized to view users.";

/**
 * User list (Requirements 2.3, 2.4, 9.3, 9.4). Access is decided by the backend only:
 * the request is always made and a 403 is shown as the error state.
 * Users are cross-site, so no timestamps are shown.
 */
export function AdminView() {
  const users = useAdminUsers();

  if (users.isPending) return <LoadingState label="Loading users…" />;
  if (users.isError) {
    const error = users.error;
    if (error instanceof ApiError) {
      return <ErrorState error={error.status === 403 ? NOT_AUTHORIZED_MESSAGE : error} />;
    }
    return <ErrorState />;
  }
  if (users.data.length === 0) return <EmptyState message="No users found." />;

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Administration</h1>
      <table className="w-full text-left text-sm">
        <caption className="mb-2 text-left font-medium">Users</caption>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Email</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          {users.data.map((user) => (
            <tr key={user.id}>
              <td>{user.full_name}</td>
              <td>{user.email}</td>
              <td>{user.is_active ? "Active" : "Inactive"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
