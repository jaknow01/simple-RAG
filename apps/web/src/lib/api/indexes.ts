import { apiGet, apiPost, apiDelete } from "./client"
import type {
  Index,
  IndexSummary,
  IndexCreateRequest,
  IndexBuildRequest,
  IndexBuildResponse,
  IndexStats,
  PaginatedResponse,
  APIResponse,
} from "./types"

export const indexesApi = {
  list: (skip = 0, limit = 20, datasetId?: string) =>
    apiGet<PaginatedResponse<IndexSummary>>("/indexes", {
      skip,
      limit,
      dataset_id: datasetId,
    }),

  get: (id: string) => apiGet<Index>(`/indexes/${id}`),

  getStats: (id: string) => apiGet<IndexStats>(`/indexes/${id}/stats`),

  create: (data: IndexCreateRequest) => apiPost<Index>("/indexes", data),

  build: (id: string, data: IndexBuildRequest = {}) =>
    apiPost<IndexBuildResponse>(`/indexes/${id}/build`, data),

  delete: (id: string) => apiDelete<APIResponse>(`/indexes/${id}`),
}
