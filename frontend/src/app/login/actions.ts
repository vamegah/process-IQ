"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { loginRequest } from "@/services/auth";
import { setSessionCookies } from "@/services/session";
import {
  INVALID_CREDENTIALS_MESSAGE,
  INVALID_INPUT_MESSAGE,
  THROTTLED_MESSAGE,
  UNAVAILABLE_MESSAGE,
  loginSchema,
  type LoginActionResult,
} from "./schema";

/**
 * Signs in against the backend and stores the tokens in httpOnly cookies (Requirement 9.2).
 * Returns an error result on failure; on success it redirects and does not return.
 * The backend call lives in services/auth.ts. The password and tokens are never logged or returned.
 */
export async function loginAction(input: unknown): Promise<LoginActionResult> {
  const parsed = loginSchema.safeParse(input);
  if (!parsed.success) {
    return { error: INVALID_INPUT_MESSAGE };
  }

  const result = await loginRequest(parsed.data.email, parsed.data.password);
  switch (result.status) {
    case "invalid_credentials":
      return { error: INVALID_CREDENTIALS_MESSAGE };
    case "throttled":
      return {
        error:
          result.retryAfter === undefined
            ? THROTTLED_MESSAGE
            : `${THROTTLED_MESSAGE} Retry in ${result.retryAfter} seconds.`,
      };
    case "unavailable":
      return { error: UNAVAILABLE_MESSAGE };
    case "success":
      setSessionCookies(await cookies(), result.tokens);
      redirect("/dashboard");
  }
}
