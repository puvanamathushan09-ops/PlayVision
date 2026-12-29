const rawBaseUrl = import.meta.env.VITE_API_BASE_URL as string | undefined;

export const env = {
  apiBaseUrl: (rawBaseUrl ?? "http://127.0.0.1:8000").replace(/\/+$/, ""),
} as const;
