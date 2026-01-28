import { apiGet, apiPost, apiDelete, apiUpload } from "./client"
import type {
  Document,
  DocumentSummary,
  DocumentUploadResponse,
  DocumentParseRequest,
  DocumentParseResponse,
  PaginatedResponse,
  APIResponse,
} from "./types"

export const documentsApi = {
  listByDataset: (datasetId: string, skip = 0, limit = 20) =>
    apiGet<PaginatedResponse<DocumentSummary>>(`/documents/dataset/${datasetId}`, {
      skip,
      limit,
    }),

  get: (id: string) => apiGet<Document>(`/documents/${id}`),

  upload: (datasetId: string, file: File) =>
    apiUpload<DocumentUploadResponse>(`/documents/upload/${datasetId}`, file),

  parse: (id: string, data: DocumentParseRequest = {}) =>
    apiPost<DocumentParseResponse>(`/documents/${id}/parse`, data),

  delete: (id: string) => apiDelete<APIResponse>(`/documents/${id}`),
}
