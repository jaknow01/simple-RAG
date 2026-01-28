import { apiGet } from "./client"
import type { HealthResponse } from "./types"

export const healthApi = {
  check: () => apiGet<HealthResponse>("/health"),

  ready: () => apiGet<{ status: string }>("/ready"),

  live: () => apiGet<{ status: string }>("/live"),
}
