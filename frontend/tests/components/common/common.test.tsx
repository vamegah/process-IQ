import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { IllustrativeDataBadge } from "@/components/common/IllustrativeDataBadge";
import { KpiTile } from "@/components/common/KpiTile";
import { LoadingState } from "@/components/common/LoadingState";
import { ApiError } from "@/services/apiClient";

afterEach(() => cleanup());

describe("shared state components", () => {
  it("LoadingState is a polite status with a text label", () => {
    render(<LoadingState label="Loading dashboard…" />);
    const el = screen.getByRole("status");
    expect(el).toHaveAttribute("aria-live", "polite");
    expect(el).toHaveTextContent("Loading dashboard…");
  });

  it("EmptyState shows the message", () => {
    render(<EmptyState message="No accessible sites." />);
    expect(screen.getByText("No accessible sites.")).toBeInTheDocument();
  });

  it("ErrorState shows a string message in an alert", () => {
    render(<ErrorState error="Could not load." />);
    expect(screen.getByRole("alert")).toHaveTextContent("Could not load.");
  });

  it("ErrorState shows only the ApiError message, not details", () => {
    const error = new ApiError({
      status: 500,
      code: "server_error",
      message: "Server error.",
      details: { trace: "SECRET_TRACE" },
      requestId: "rid-1",
    });
    render(<ErrorState error={error} />);
    const el = screen.getByRole("alert");
    expect(el).toHaveTextContent("Server error.");
    expect(el).not.toHaveTextContent("SECRET_TRACE");
  });

  it("ErrorState falls back to a generic message", () => {
    render(<ErrorState />);
    expect(screen.getByRole("alert")).toHaveTextContent("Something went wrong.");
  });

  it("IllustrativeDataBadge shows the exact text", () => {
    render(<IllustrativeDataBadge />);
    expect(screen.getByText("Illustrative data")).toBeVisible();
  });

  it("KpiTile shows the badge for demo and not for records", () => {
    const { rerender } = render(<KpiTile label="OEE" value={85} unit="%" source="demo" />);
    expect(screen.getByRole("heading", { name: "OEE" })).toBeInTheDocument();
    expect(screen.getByText("85")).toBeInTheDocument();
    expect(screen.getByText("Illustrative data")).toBeInTheDocument();
    rerender(<KpiTile label="OEE" value={85} unit="%" source="records" />);
    expect(screen.queryByText("Illustrative data")).not.toBeInTheDocument();
  });
});
