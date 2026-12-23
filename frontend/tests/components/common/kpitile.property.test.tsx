import * as fc from "fast-check";
import { cleanup, render } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { KpiTile, type KpiTileProps } from "@/components/common/KpiTile";

const NUM_RUNS = 200;
const SEED = 20240117;
const BADGE_TEXT = "Illustrative data";

const lookalike = fc.constantFrom(
  BADGE_TEXT,
  "illustrative data",
  `x ${BADGE_TEXT}`,
  `${BADGE_TEXT} `,
  "Demonstration data",
);

const textArb = fc.oneof(fc.string({ minLength: 1 }), fc.string({ unit: "grapheme", minLength: 1 }), lookalike);

const valueArb: fc.Arbitrary<number | string> = fc.oneof(
  fc.double({ noNaN: false }),
  fc.constantFrom(0, -0, -1, Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY),
  fc.integer(),
  textArb,
);

const propsArb: fc.Arbitrary<KpiTileProps> = fc.record({
  label: textArb,
  value: valueArb,
  unit: fc.option(textArb, { nil: undefined }),
  source: fc.constantFrom<"records" | "demo">("records", "demo"),
});

// Feature: 00-platform-foundation, Property 12: Demonstration values are always labeled
describe("Property 12: Demonstration values are always labeled", () => {
  it("**Validates: Requirements 8.5** shows the Illustrative data badge exactly when source is demo", () => {
    fc.assert(
      fc.property(propsArb, (props) => {
        try {
          const { container } = render(<KpiTile {...props} />);
          const tile = container.querySelector("section");
          expect(tile).not.toBeNull();
          // The badge is the only span that is a direct child of the tile;
          // the unit span lives inside the value paragraph, the label inside the heading.
          const badges = Array.from(tile!.querySelectorAll(":scope > span")).filter(
            (el) => el.textContent === BADGE_TEXT,
          );
          if (props.source === "demo") {
            expect(badges).toHaveLength(1);
            expect(badges[0].closest("[aria-hidden='true']")).toBeNull();
            expect(badges[0].hasAttribute("hidden")).toBe(false);
          } else {
            expect(badges).toHaveLength(0);
            expect(tile!.querySelectorAll(":scope > span")).toHaveLength(0);
          }
        } finally {
          cleanup();
        }
      }),
      { numRuns: NUM_RUNS, seed: SEED },
    );
  });
});
