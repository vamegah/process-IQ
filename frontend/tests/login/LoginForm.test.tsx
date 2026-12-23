import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const loginActionMock = vi.fn();
vi.mock("@/app/login/actions", () => ({ loginAction: (v: unknown) => loginActionMock(v) }));

import { LoginForm } from "@/app/login/LoginForm";

beforeEach(() => loginActionMock.mockReset());
afterEach(() => cleanup());

describe("LoginForm", () => {
  it("shows field validation errors tied by aria-describedby and does not call the action", async () => {
    const user = userEvent.setup();
    render(<LoginForm />);
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    const email = await screen.findByLabelText("Email");
    expect(await screen.findByText("Enter your email address.")).toBeInTheDocument();
    expect(email).toHaveAttribute("aria-describedby", "email-error");
    expect(screen.getByLabelText("Password")).toHaveAttribute("aria-describedby", "password-error");
    expect(loginActionMock).not.toHaveBeenCalled();
  });

  it("shows the server error in an alert region", async () => {
    loginActionMock.mockResolvedValue({ error: "Invalid email or password." });
    const user = userEvent.setup();
    render(<LoginForm />);
    await user.type(screen.getByLabelText("Email"), "user@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Invalid email or password."));
    expect(loginActionMock).toHaveBeenCalledWith({ email: "user@example.com", password: "wrong" });
  });
});
