import { apiGet, apiPost, apiPatch, apiDelete } from "./client"
import type {
  Dataset,
  DatasetSummary,
  DatasetCreateRequest,
  DatasetUpdateRequest,
  PaginatedResponse,
  APIResponse,
} from "./types"

export const datasetsApi = {
  list: (skip = 0, limit = 20) =>
    apiGet<PaginatedResponse<DatasetSummary>>("/datasets", { skip, limit }),

  get: (id: string) => apiGet<Dataset>(`/datasets/${id}`),

  create: (data: DatasetCreateRequest) => apiPost<Dataset>("/datasets", data),

  update: (id: string, data: DatasetUpdateRequest) =>
    apiPatch<Dataset>(`/datasets/${id}`, data),

  delete: (id: string) => apiDelete<APIResponse>(`/datasets/${id}`),
}
