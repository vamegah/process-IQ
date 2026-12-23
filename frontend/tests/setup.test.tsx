import { render, screen } from "@testing-library/react";
import { axe } from "vitest-axe";
import { describe, expect, it } from "vitest";

describe("test tooling", () => {
  it("renders an element and passes an axe check", async () => {
    const { container } = render(<main><h1>Setup check</h1></main>);
    expect(screen.getByRole("heading", { name: "Setup check" })).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });
});
