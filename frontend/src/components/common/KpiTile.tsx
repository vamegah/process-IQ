import { IllustrativeDataBadge } from "./IllustrativeDataBadge";

export interface KpiTileProps {
  label: string;
  /** Displayed exactly as given. The tile computes nothing (R-02). */
  value: number | string;
  unit?: string;
  /** "demo" shows the Illustrative data label (Requirement 8.5). */
  source: "records" | "demo";
}

/** KPI_Tile: one labelled measure. */
export function KpiTile({ label, value, unit, source }: KpiTileProps) {
  return (
    <section className="rounded border p-4" aria-label={label}>
      <h3 className="text-sm font-medium">{label}</h3>
      <p className="text-2xl font-semibold">
        {value}
        {unit ? <span className="ml-1 text-base font-normal">{unit}</span> : null}
      </p>
      {source === "demo" ? <IllustrativeDataBadge /> : null}
    </section>
  );
}
