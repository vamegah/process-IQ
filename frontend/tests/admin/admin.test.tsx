import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AdminView } from "@/app/admin/AdminView";
import { ApiError } from "@/services/apiClient";

const state = vi.hoisted(() => ({ users: {} as Record<string, unknown> }));
vi.mock("@/app/admin/hooks", () => ({ useAdminUsers: () => state.users }));

const apiError = (status: number, message: string) =>
  new ApiError({ status, code: "x", message, details: {}, requestId: null });

beforeEach(() => {
  state.users = { isPending: false, isError: false, data: [] };
});
afterEach(() => cleanup());

describe("Admin", () => {
  it("shows a loading state", () => {
    state.users = { isPending: true, isError: false, data: undefined };
    render(<AdminView />);
    expect(screen.getByRole("status")).toHaveTextContent(/loading/i);
  });

  it("renders the user list", () => {
    state.users = {
      isPending: false,
      isError: false,
      data: [
        { id: "u1", email: "a@x.com", full_name: "Ann Admin", is_active: true },
        { id: "u2", email: "b@x.com", full_name: "Bob Off", is_active: false },
      ],
    };
    render(<AdminView />);
    const table = screen.getByRole("table", { name: "Users" });
    expect(within(table).getByText("Ann Admin")).toBeInTheDocument();
    expect(within(table).getByText("b@x.com")).toBeInTheDocument();
    expect(within(table).getByText("Active")).toBeInTheDocument();
    expect(within(table).getByText("Inactive")).toBeInTheDocument();
    expect(within(table).getAllByRole("columnheader")).toHaveLength(3);
  });

  it("shows the not-authorized error on 403", () => {
    state.users = { isPending: false, isError: true, data: undefined, error: apiError(403, "Denied.") };
    render(<AdminView />);
    expect(screen.getByRole("alert")).toHaveTextContent("You are not authorized to view users.");
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("shows a generic error", () => {
    state.users = { isPending: false, isError: true, data: undefined, error: apiError(500, "Server broke.") };
    render(<AdminView />);
    expect(screen.getByRole("alert")).toHaveTextContent("Server broke.");
  });

  it("shows an empty state for an empty list", () => {
    render(<AdminView />);
    expect(screen.getByText("No users found.")).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
  });
});
