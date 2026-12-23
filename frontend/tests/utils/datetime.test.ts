import { describe, expect, it } from "vitest";
import { formatInSiteTimezone } from "@/utils/datetime";

describe("formatInSiteTimezone", () => {
  it("renders a UTC instant in America/New_York (UTC-5 in January)", () => {
    expect(formatInSiteTimezone("2024-01-15T19:00:00Z", "America/New_York")).toBe("01/15/2024, 14:00 EST");
  });
  it("renders a UTC instant in Asia/Tokyo (UTC+9, next calendar day)", () => {
    expect(formatInSiteTimezone("2024-01-15T19:00:00Z", "Asia/Tokyo")).toBe("01/16/2024, 04:00 GMT+9");
  });
  it("handles the US spring-forward boundary (2024-03-10 07:00Z)", () => {
    expect(formatInSiteTimezone("2024-03-10T06:59:00Z", "America/New_York")).toBe("03/10/2024, 01:59 EST");
    expect(formatInSiteTimezone("2024-03-10T07:00:00Z", "America/New_York")).toBe("03/10/2024, 03:00 EDT");
  });
  it("throws RangeError for an invalid zone", () => {
    expect(() => formatInSiteTimezone("2024-01-15T19:00:00Z", "Not/AZone")).toThrow(RangeError);
  });
  it("throws RangeError for an invalid ISO string", () => {
    expect(() => formatInSiteTimezone("not-a-date", "UTC")).toThrow(RangeError);
  });
});
