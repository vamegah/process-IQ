/** Fixed locale so output does not vary with the browser or server locale. */
const LOCALE = "en-US";

/**
 * Formats a UTC ISO 8601 instant in an IANA timezone, e.g. "01/15/2024, 14:00 EST".
 * Includes date, 24-hour time and the short zone name.
 * Throws RangeError if `utcIso` is not a valid date or `ianaZone` is not a valid IANA zone.
 */
export function formatInSiteTimezone(utcIso: string, ianaZone: string): string {
  const instant = new Date(utcIso);
  if (Number.isNaN(instant.getTime())) {
    throw new RangeError(`Invalid ISO date-time: ${JSON.stringify(utcIso)}`);
  }
  let formatter: Intl.DateTimeFormat;
  try {
    formatter = new Intl.DateTimeFormat(LOCALE, {
      timeZone: ianaZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
      timeZoneName: "short",
    });
  } catch {
    throw new RangeError(`Invalid IANA timezone: ${JSON.stringify(ianaZone)}`);
  }
  return formatter.format(instant);
}
