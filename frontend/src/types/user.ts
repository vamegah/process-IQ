/** One Role held at one Site. Matches UserSiteRoleSerializer. */
export interface UserSiteRole {
  site_id: string;
  site_name: string;
  role: string;
}

/** GET /api/v1/users/me/. Matches MeSerializer. */
export interface User {
  id: string;
  email: string;
  full_name: string;
  site_roles: UserSiteRole[];
}
