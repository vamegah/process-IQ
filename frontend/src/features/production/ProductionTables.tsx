import { formatInSiteTimezone } from "@/utils/datetime";
import type { ProductionLine, Workstation } from "./types";

const CELL = "border px-2 py-1 text-left";

export function ProductionLinesTable({ lines, timezone }: { lines: ProductionLine[]; timezone: string }) {
  return (
    <table className="w-full border-collapse">
      <caption className="mb-2 text-left font-medium">Production lines</caption>
      <thead>
        <tr>
          <th scope="col" className={CELL}>Name</th>
          <th scope="col" className={CELL}>Status</th>
          <th scope="col" className={CELL}>Created</th>
          <th scope="col" className={CELL}>Updated</th>
        </tr>
      </thead>
      <tbody>
        {lines.map((line) => (
          <tr key={line.id}>
            <th scope="row" className={CELL}>{line.name}</th>
            <td className={CELL}>{line.status}</td>
            <td className={CELL}>{formatInSiteTimezone(line.created_at, timezone)}</td>
            <td className={CELL}>{formatInSiteTimezone(line.updated_at, timezone)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function WorkstationsTable({
  workstations,
  lines,
  timezone,
}: {
  workstations: Workstation[];
  lines: ProductionLine[];
  timezone: string;
}) {
  const lineNames = new Map(lines.map((line) => [line.id, line.name]));
  return (
    <table className="w-full border-collapse">
      <caption className="mb-2 text-left font-medium">Workstations</caption>
      <thead>
        <tr>
          <th scope="col" className={CELL}>Production line</th>
          <th scope="col" className={CELL}>Sequence</th>
          <th scope="col" className={CELL}>Name</th>
          <th scope="col" className={CELL}>Status</th>
          <th scope="col" className={CELL}>Created</th>
          <th scope="col" className={CELL}>Updated</th>
        </tr>
      </thead>
      <tbody>
        {workstations.map((ws) => (
          <tr key={ws.id}>
            <td className={CELL}>{lineNames.get(ws.production_line_id) ?? "Unknown line"}</td>
            <td className={CELL}>{ws.sequence}</td>
            <th scope="row" className={CELL}>{ws.name}</th>
            <td className={CELL}>{ws.status}</td>
            <td className={CELL}>{formatInSiteTimezone(ws.created_at, timezone)}</td>
            <td className={CELL}>{formatInSiteTimezone(ws.updated_at, timezone)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
