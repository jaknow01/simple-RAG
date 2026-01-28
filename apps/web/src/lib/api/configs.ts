import { apiGet, apiPost, apiPatch, apiDelete } from "./client"
import type {
  RAGConfig,
  RAGConfigSummary,
  RAGConfigCreateRequest,
  RAGConfigUpdateRequest,
  DefaultConfigResponse,
  PaginatedResponse,
  APIResponse,
} from "./types"

export const configsApi = {
  list: (skip = 0, limit = 20) =>
    apiGet<PaginatedResponse<RAGConfigSummary>>("/configs", { skip, limit }),

  get: (id: string) => apiGet<RAGConfig>(`/configs/${id}`),

  getDefaults: () => apiGet<DefaultConfigResponse>("/configs/defaults"),

  create: (data: RAGConfigCreateRequest) => apiPost<RAGConfig>("/configs", data),

  update: (id: string, data: RAGConfigUpdateRequest) =>
    apiPatch<RAGConfig>(`/configs/${id}`, data),

  clone: (id: string, name: string) =>
    apiPost<RAGConfig>(`/configs/${id}/clone?name=${encodeURIComponent(name)}`),

  delete: (id: string) => apiDelete<APIResponse>(`/configs/${id}`),
}
