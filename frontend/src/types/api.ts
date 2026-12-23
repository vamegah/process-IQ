/** Controlled_Error_Response body, as built by backend/config/common/exceptions.py. */
export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown> | unknown[];
  };
}

/** DRF PageNumberPagination envelope (PAGE_SIZE 50). */
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
