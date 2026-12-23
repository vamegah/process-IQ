/** One row of GET /api/v1/users/. Matches UserListSerializer (not the /users/me/ User type). */
export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
}
