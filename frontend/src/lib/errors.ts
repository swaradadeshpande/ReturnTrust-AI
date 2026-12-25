import axios from "axios";

/** Turn any thrown value into a message that is safe and useful to show a user. */
export function errorMessage(err: unknown, fallback = "Something went wrong. Please try again."): string {
  if (axios.isAxiosError(err)) {
    if (!err.response) return "Can't reach the server. Check that the backend is running and VITE_API_URL is correct.";
    const { status, data } = err.response;
    const detail = (data as { detail?: unknown } | undefined)?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      // FastAPI validation errors: [{loc: [...], msg: "..."}]
      return detail.map((d: { loc?: (string | number)[]; msg?: string }) =>
        `${(d.loc ?? []).filter((x) => x !== "body").join(".")}: ${d.msg ?? "invalid"}`).join("; ");
    }
    if (status === 403) return "You don't have permission to do that.";
    if (status === 429) return "Too many attempts. Please wait a few minutes.";
    if (status >= 500) return "The server hit an error. Please try again.";
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

export const httpStatus = (err: unknown): number | undefined =>
  axios.isAxiosError(err) ? err.response?.status : undefined;
