import { apiPost } from "./client"
import type {
  QueryRequest,
  QueryResponse,
  ChatRequest,
  ChatResponse,
  SimilaritySearchRequest,
  SimilaritySearchResponse,
} from "./types"

export const queriesApi = {
  query: (data: QueryRequest) => apiPost<QueryResponse>("/query", data),

  retrieve: (data: QueryRequest) =>
    apiPost<QueryResponse>("/query/retrieve", { ...data, generate_answer: false }),

  chat: (data: ChatRequest) => apiPost<ChatResponse>("/query/chat", data),

  similarity: (data: SimilaritySearchRequest) =>
    apiPost<SimilaritySearchResponse>("/query/similarity", data),
}
