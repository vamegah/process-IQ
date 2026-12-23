/** GET /api/v1/sites/ item. Matches SiteSerializer. */
export interface Site {
  id: string;
  name: string;
  location: string;
  timezone: string;
  organization_id: string;
  organization_name: string;
}
