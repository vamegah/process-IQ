import { ApiError } from "@/services/apiClient";

export interface ErrorStateProps {
  /** An ApiError (its user-facing message is shown) or a plain message. */
  error?: ApiError | string;
}

const FALLBACK_MESSAGE = "Something went wrong. Please try again.";

/** Error state (Requirements 8.3, 9.4). Shows only the message, never details or stack traces. */
export function ErrorState({ error }: ErrorStateProps) {
  const message =
    typeof error === "string" ? error : error instanceof ApiError ? error.message : FALLBACK_MESSAGE;
  return <div role="alert">{message || FALLBACK_MESSAGE}</div>;
}
