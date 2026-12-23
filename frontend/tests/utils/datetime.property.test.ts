import * as fc from "fast-check";
import { describe, it } from "vitest";
import { formatInSiteTimezone } from "@/utils/datetime";

const NUM_RUNS = 200;
const SEED = 20240115;

const FIXED_ZONES = [
  "UTC",
  "America/New_York",
  "America/Los_Angeles",
  "America/Sao_Paulo",
  "Europe/London",
  "Europe/Berlin",
  "Asia/Tokyo",
  "Asia/Kolkata",
  "Asia/Kathmandu",
  "Australia/Adelaide",
  "Australia/Sydney",
  "Pacific/Auckland",
  "Pacific/Kiritimati",
];

const supportedZones: string[] =
  typeof Intl.supportedValuesOf === "function" ? Intl.supportedValuesOf("timeZone") : [];

const ALL_ZONES = Array.from(new Set([...FIXED_ZONES, ...supportedZones]));

const instantArb = fc
  .date({ min: new Date("1970-01-01T00:00:00Z"), max: new Date("2100-12-31T23:59:59Z"), noInvalidDate: true })
  .map((d) => d.toISOString());

/** Independent oracle: calendar fields of the instant in the zone, via formatToParts. */
function expectedFields(utcIso: string, zone: string): string {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: zone,
    year: "numeric",
    month: "numeric",
    day: "numeric",
    hour: "numeric",
    minute: "numeric",
    hourCycle: "h23",
  }).formatToParts(new Date(utcIso));
  const get = (type: string): number => Number(parts.find((p) => p.type === type)?.value);
  return [get("year"), get("month"), get("day"), get("hour"), get("minute")].join("-");
}

/** Reads the fields back out of the formatter's actual output, e.g. "01/15/2024, 14:00 EST". */
function parseOutput(output: string): string {
  const m = /^(\d{2})\/(\d{2})\/(\d{4}), (\d{2}):(\d{2}) \S+/.exec(output);
  if (!m) throw new Error(`Unparseable formatter output: ${output}`);
  const [, month, day, year, hour, minute] = m;
  return [year, month, day, hour, minute].map(Number).join("-");
}

describe("formatInSiteTimezone properties", () => {
  // Feature: 00-platform-foundation, Property 14: Timestamps render in the site's timezone
  // Validates: Requirements 9.7
  it("Property 14: output has the same date, hour and minute as the instant in that zone", () => {
    fc.assert(
      fc.property(instantArb, fc.constantFrom(...ALL_ZONES), (iso, zone) => {
        return parseOutput(formatInSiteTimezone(iso, zone)) === expectedFields(iso, zone);
      }),
      { numRuns: NUM_RUNS, seed: SEED },
    );
  });

  // Feature: 00-platform-foundation, Property 14: Timestamps render in the site's timezone
  // Validates: Requirements 9.7
  it("Property 14: unknown IANA zones always throw RangeError", () => {
    const known = new Set(ALL_ZONES.map((z) => z.toLowerCase()));
    const badZoneArb = fc
      .stringMatching(/^[A-Za-z]{1,12}$/)
      .map((s) => `Nowhere/${s}`)
      .filter((z) => !known.has(z.toLowerCase()));
    fc.assert(
      fc.property(instantArb, badZoneArb, (iso, zone) => {
        try {
          formatInSiteTimezone(iso, zone);
          return false;
        } catch (e) {
          return e instanceof RangeError;
        }
      }),
      { numRuns: NUM_RUNS, seed: SEED },
    );
  });
});
