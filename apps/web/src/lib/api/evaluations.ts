import { apiGet, apiPost, apiPatch, apiDelete } from "./client"
import type {
  EvaluationSet,
  EvaluationSetSummary,
  EvaluationSetCreateRequest,
  EvaluationSetUpdateRequest,
  EvaluationRun,
  EvaluationRunSummary,
  EvaluationRunRequest,
  EvaluationRunStartResponse,
  EvaluationCompareRequest,
  EvaluationCompareResponse,
  PaginatedResponse,
  APIResponse,
} from "./types"

export const evaluationsApi = {
  // Evaluation Sets
  listSets: (skip = 0, limit = 20, datasetId?: string) =>
    apiGet<PaginatedResponse<EvaluationSetSummary>>("/evaluations/sets", {
      skip,
      limit,
      dataset_id: datasetId,
    }),

  getSet: (id: string) => apiGet<EvaluationSet>(`/evaluations/sets/${id}`),

  createSet: (data: EvaluationSetCreateRequest) =>
    apiPost<EvaluationSet>("/evaluations/sets", data),

  updateSet: (id: string, data: EvaluationSetUpdateRequest) =>
    apiPatch<EvaluationSet>(`/evaluations/sets/${id}`, data),

  deleteSet: (id: string) => apiDelete<APIResponse>(`/evaluations/sets/${id}`),

  uploadJson: async (
    file: File,
    name: string,
    datasetId: string,
    description?: string,
    metadata?: Record<string, any>
  ) => {
    const formData = new FormData()
    formData.append("file", file)

    const params = new URLSearchParams({
      name,
      dataset_id: datasetId,
    })
    if (description) {
      params.append("description", description)
    }
    if (metadata) {
      params.append("metadata", JSON.stringify(metadata))
    }

    const response = await fetch(
      `/api/v1/evaluations/sets/upload-json?${params.toString()}`,
      {
        method: "POST",
        body: formData,
      }
    )

    if (!response.ok) {
      let detail: string | undefined
      try {
        const error = await response.json()
        detail = error.detail || error.error || error.message
      } catch {
        detail = response.statusText
      }
      throw new Error(detail || "Upload failed")
    }

    return response.json() as Promise<EvaluationSet>
  },

  // Evaluation Runs
  run: (data: EvaluationRunRequest) =>
    apiPost<EvaluationRunStartResponse>("/evaluations/run", data),

  listRuns: (skip = 0, limit = 20, indexId?: string, evalSetId?: string) =>
    apiGet<PaginatedResponse<EvaluationRunSummary>>("/evaluations/runs", {
      skip,
      limit,
      index_id: indexId,
      eval_set_id: evalSetId,
    }),

  getRun: (id: string) => apiGet<EvaluationRun>(`/evaluations/runs/${id}`),

  compare: (data: EvaluationCompareRequest) =>
    apiPost<EvaluationCompareResponse>("/evaluations/compare", data),
}
