export const AUTH_EXPIRED_MESSAGE = "Login expired. Please log in again.";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getErrorMessage(error: unknown, fallback = "Request failed.") {
  if (error instanceof Error && error.message.trim()) {
    return error.message;
  }
  if (typeof error === "string" && error.trim()) {
    return error;
  }
  return fallback;
}

export async function responseErrorMessage(response: Response) {
  const text = await response.text();
  if (!text.trim()) return response.statusText || "Request failed.";
  try {
    const parsed = JSON.parse(text) as { detail?: unknown };
    if (typeof parsed.detail === "string") return parsed.detail;
  } catch {
    return text;
  }
  return text;
}

export async function createResponseError(response: Response) {
  if (response.status === 401) {
    localStorage.removeItem("access_token");
    return new ApiError(AUTH_EXPIRED_MESSAGE, response.status);
  }
  return new ApiError(await responseErrorMessage(response), response.status);
}
