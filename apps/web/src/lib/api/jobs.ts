import { apiGet, apiPost, apiDelete } from "./client"
import type {
  Job,
  JobSummary,
  JobProgress,
  JobCancelResponse,
  JobType,
  JobStatus,
  PaginatedResponse,
  APIResponse,
} from "./types"

export const jobsApi = {
  list: (
    skip = 0,
    limit = 20,
    filters?: {
      job_type?: JobType
      status?: JobStatus
      target_id?: string
      target_type?: string
    }
  ) =>
    apiGet<PaginatedResponse<JobSummary>>("/jobs", {
      skip,
      limit,
      ...filters,
    }),

  listRunning: () => apiGet<JobSummary[]>("/jobs/running"),

  listPending: (jobType?: JobType) =>
    apiGet<JobSummary[]>("/jobs/pending", { job_type: jobType }),

  get: (id: string) => apiGet<Job>(`/jobs/${id}`),

  getProgress: (id: string) => apiGet<JobProgress>(`/jobs/${id}/progress`),

  cancel: (id: string) => apiPost<JobCancelResponse>(`/jobs/${id}/cancel`),

  delete: (id: string) => apiDelete<APIResponse>(`/jobs/${id}`),
}
