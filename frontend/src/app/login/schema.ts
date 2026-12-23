import { z } from "zod";

/** Shared by the login form (client) and the login server action (server). */
export const loginSchema = z.object({
  email: z.string().trim().min(1, "Enter your email address.").email("Enter a valid email address."),
  password: z.string().min(1, "Enter your password."),
});

export type LoginInput = z.infer<typeof loginSchema>;

export interface LoginActionResult {
  error: string;
}

export const INVALID_CREDENTIALS_MESSAGE = "Invalid email or password.";
export const THROTTLED_MESSAGE = "Too many sign-in attempts. Try again later.";
export const UNAVAILABLE_MESSAGE = "Sign-in is unavailable. Try again later.";
export const INVALID_INPUT_MESSAGE = "Enter a valid email address and password.";
