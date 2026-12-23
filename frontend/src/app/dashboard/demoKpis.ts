// DEMO_DATA: illustrative placeholder values only (R-08, T5). They are fixed literals, not
// computed and not derived from stored manufacturing records. They stay until the analytics
// engine (spec 02) and capacity intelligence (spec 03) provide real values.

export interface DemoKpi {
  label: string;
  value: number | string;
  unit?: string;
  source: "demo";
}

// DEMO_DATA
export const DEMO_KPIS: readonly DemoKpi[] = [
  { label: "First Pass Yield", value: 96.4, unit: "%", source: "demo" },
  { label: "Open Defects", value: 12, source: "demo" },
  { label: "OEE", value: 78.2, unit: "%", source: "demo" },
  { label: "Active Improvements", value: 5, source: "demo" },
  { label: "Capacity Utilization", value: 84.0, unit: "%", source: "demo" },
  { label: "Demand Forecast", value: 1200, unit: "units/day", source: "demo" },
  { label: "Capacity Gap", value: 80, unit: "units/day", source: "demo" },
  { label: "Remaining Capacity", value: 16.0, unit: "%", source: "demo" },
];
