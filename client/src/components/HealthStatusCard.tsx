import { useCallback, useEffect, useState } from "react";
import { env } from "../config/env";
import { fetchHealthStatus } from "../services/api";
import type { HealthResponse } from "../types/health";

type ConnectionState = "loading" | "connected" | "error";

export function HealthStatusCard() {
  const [state, setState] = useState<ConnectionState>("loading");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const checkHealth = useCallback(async (signal?: AbortSignal) => {
    setState("loading");
    setErrorMessage(null);

    try {
      const data = await fetchHealthStatus(signal);
      setHealth(data);
      setState("connected");
    } catch (error) {
      if (signal?.aborted) {
        return;
      }
      setHealth(null);
      setErrorMessage(
        error instanceof Error ? error.message : "Unable to reach backend API."
      );
      setState("error");
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void checkHealth(controller.signal);
    return () => controller.abort();
  }, [checkHealth]);

  const badgeLabel =
    state === "connected"
      ? "Connected"
      : state === "loading"
        ? "Checking..."
        : "Disconnected";

  return (
    <section className="status-card" aria-live="polite">
      <div className="status-header">
        <div>
          <p className="eyebrow">Backend Connectivity</p>
          <h2>API Health Check</h2>
        </div>
        <span className={`badge badge-${state}`}>{badgeLabel}</span>
      </div>

      <dl className="status-grid">
        <div>
          <dt>Endpoint</dt>
          <dd>{env.apiBaseUrl}/api/health</dd>
        </div>
        <div>
          <dt>Application</dt>
          <dd>{health?.app ?? "—"}</dd>
        </div>
        <div>
          <dt>Status</dt>
          <dd>{health?.status ?? "—"}</dd>
        </div>
        <div>
          <dt>Version</dt>
          <dd>{health?.version ?? "—"}</dd>
        </div>
        <div>
          <dt>Environment</dt>
          <dd>{health?.environment ?? "—"}</dd>
        </div>
      </dl>

      {state === "error" && errorMessage ? (
        <p className="error-text">{errorMessage}</p>
      ) : null}

      <button
        type="button"
        className="refresh-button"
        onClick={() => void checkHealth()}
        disabled={state === "loading"}
      >
        {state === "loading" ? "Checking..." : "Re-check Connection"}
      </button>
    </section>
  );
}
