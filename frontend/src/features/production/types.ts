/** Item of GET /api/v1/production/lines/. Matches ProductionLineSerializer (read fields). */
export interface ProductionLine {
  id: string;
  site_id: string;
  department_id: string;
  name: string;
  status: "active" | "inactive";
  created_at: string;
  updated_at: string;
}

/** Item of GET /api/v1/production/workstations/. Matches WorkstationSerializer (read fields). */
export interface Workstation {
  id: string;
  production_line_id: string;
  site_id: string;
  name: string;
  sequence: number;
  status: "active" | "inactive";
  created_at: string;
  updated_at: string;
}
