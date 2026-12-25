import { z } from "zod";

/** Mirrors the backend rule (auth/security.py validate_password_strength) — the server is still the authority. */
export const passwordRules = z.string()
  .min(8, "At least 8 characters").max(128, "At most 128 characters")
  .regex(/[a-z]/, "Add a lowercase letter").regex(/[A-Z]/, "Add an uppercase letter").regex(/\d/, "Add a number");

export const emailRule = z.string().trim().min(1, "Enter an email").email("Enter a valid email address");
