// API Types matching backend schemas

// ============== Common Types ==============

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  skip: number
  limit: number
}

export interface APIResponse {
  success: boolean
  message?: string
}

export interface ErrorResponse {
  success: false
  error: string
  detail?: string
  code?: string
}

// ============== Enums ==============

export type DocumentType = "pdf" | "txt" | "md" | "csv" | "json" | "html" | "docx" | "unknown"
export type DocumentStatus = "pending" | "processing" | "ready" | "failed"
export type IndexStatus = "pending" | "building" | "ready" | "failed" | "stale"
export type JobStatus = "pending" | "running" | "succeeded" | "failed" | "cancelled"
export type JobType = "index_build" | "document_parse" | "evaluation_run" | "dataset_import"
export type ChunkingStrategy = "token" | "sentence" | "semantic" | "fixed"
export type EmbeddingProvider = "openai" | "huggingface" | "local"
export type RetrievalMode = "dense" | "sparse" | "hybrid"
export type LLMProvider = "openai" | "google" | "anthropic" | "local"

// ============== Health ==============

export interface HealthResponse {
  status: string
  version: string
  services: Record<string, string>
}

// ============== Datasets ==============

export interface Dataset {
  id: string
  name: string
  description?: string
  document_count: number
  total_size_bytes: number
  tags: string[]
  metadata: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface DatasetSummary {
  id: string
  name: string
  description?: string
  document_count: number
  total_size_bytes: number
  created_at: string
}

export interface DatasetCreateRequest {
  name: string
  description?: string
  tags?: string[]
  metadata?: Record<string, unknown>
}

export interface DatasetUpdateRequest {
  name?: string
  description?: string
  tags?: string[]
  metadata?: Record<string, unknown>
}

// ============== Documents ==============

export interface Document {
  id: string
  dataset_id: string
  filename: string
  document_type: DocumentType
  mime_type?: string
  content_hash: string
  size_bytes: number
  page_count?: number
  status: DocumentStatus
  error_message?: string
  metadata: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface DocumentSummary {
  id: string
  filename: string
  document_type: DocumentType
  size_bytes: number
  status: DocumentStatus
  created_at: string
}

export interface DocumentUploadResponse {
  id: string
  filename: string
  document_type: DocumentType
  size_bytes: number
  status: DocumentStatus
  job_id?: string
}

export interface DocumentParseRequest {
  async_processing?: boolean
}

export interface DocumentParseResponse {
  document_id: string
  status: DocumentStatus
  job_id?: string
  message: string
}

// ============== Configurations ==============

export interface ChunkingConfig {
  strategy: ChunkingStrategy
  chunk_size: number
  chunk_overlap: number
  sentences_per_chunk?: number
  breakpoint_threshold?: number
}

export interface EmbeddingConfig {
  provider: EmbeddingProvider
  model_name: string
  dimensions?: number
  batch_size: number
  ollama_url?: string
}

export interface RetrievalConfig {
  mode: RetrievalMode
  top_k: number
  alpha: number
  enable_rerank: boolean
  rerank_model?: string
  rerank_top_n?: number
}

export interface LLMConfig {
  provider: LLMProvider
  model_name: string
  temperature: number
  max_tokens: number
  ollama_url?: string
}

export interface RAGConfig {
  id: string
  name: string
  description?: string
  is_mutable: boolean
  chunking: ChunkingConfig
  embedding: EmbeddingConfig
  retrieval: RetrievalConfig
  llm: LLMConfig
  created_at: string
  updated_at: string
}

export interface RAGConfigSummary {
  id: string
  name: string
  description?: string
  is_mutable: boolean
  chunking_strategy: ChunkingStrategy
  embedding_provider: EmbeddingProvider
  retrieval_mode: RetrievalMode
  created_at: string
}

export interface RAGConfigCreateRequest {
  name: string
  description?: string
  chunking?: Partial<ChunkingConfig>
  embedding?: Partial<EmbeddingConfig>
  retrieval?: Partial<RetrievalConfig>
  llm?: Partial<LLMConfig>
}

export interface RAGConfigUpdateRequest {
  name?: string
  description?: string
  chunking?: Partial<ChunkingConfig>
  embedding?: Partial<EmbeddingConfig>
  retrieval?: Partial<RetrievalConfig>
  llm?: Partial<LLMConfig>
}

export interface DefaultConfigResponse {
  chunking: ChunkingConfig
  embedding: EmbeddingConfig
  retrieval: RetrievalConfig
  llm: LLMConfig
}

// ============== Indexes ==============

export interface Index {
  id: string
  name: string
  description?: string
  dataset_id: string
  config_id: string
  config_snapshot: Record<string, unknown>
  status: IndexStatus
  error_message?: string
  chunk_count: number
  vector_dimension?: number
  collection_name: string
  created_at: string
  updated_at: string
}

export interface IndexSummary {
  id: string
  name: string
  dataset_id: string
  status: IndexStatus
  chunk_count: number
  created_at: string
}

export interface IndexCreateRequest {
  name: string
  description?: string
  dataset_id: string
  config_id: string
}

export interface IndexBuildRequest {
  async_processing?: boolean
}

export interface IndexBuildResponse {
  index_id: string
  status: IndexStatus
  job_id?: string
  message: string
}

export interface IndexStats {
  index_id: string
  name: string
  status: IndexStatus
  chunk_count: number
  vector_dimension?: number
  collection_name: string
  dataset_name?: string
  config_name?: string
}

// ============== Queries ==============

export interface RetrievedChunk {
  text: string
  score?: number
  node_id?: string
  metadata: Record<string, unknown>
}

export interface QueryRequest {
  query: string
  index_id: string
  config_id?: string
  top_k?: number
  generate_answer?: boolean
}

export interface QueryResponse {
  query: string
  answer?: string
  chunks: RetrievedChunk[]
  metadata: Record<string, unknown>
}

export interface ChatMessage {
  role: "user" | "assistant" | "system"
  content: string
}

export interface ChatRequest {
  messages: ChatMessage[]
  index_id: string
  config_id?: string
}

export interface ChatResponse {
  message: ChatMessage
  sources: RetrievedChunk[]
  metadata: Record<string, unknown>
}

export interface SimilaritySearchRequest {
  query: string
  index_id: string
  top_k?: number
  score_threshold?: number
}

export interface SimilaritySearchResponse {
  query: string
  results: RetrievedChunk[]
  total_results: number
}

// ============== Evaluations ==============

export interface EvaluationQuestion {
  question: string
  expected_sources: string[]
  expected_answer?: string
}

export interface EvaluationMetrics {
  recall_at_3: number
  recall_at_5: number
  recall_at_10: number
  hit_rate_at_3: number
  hit_rate_at_5: number
  hit_rate_at_10: number
  mrr: number
  cer_at_3: number
  cer_at_5: number
  cer_at_10: number
  avg_latency_ms: number
  total_queries: number
  avg_answer_similarity?: number
  min_answer_similarity?: number
  max_answer_similarity?: number
  questions_with_answers: number
}

export interface EvaluationSet {
  id: string
  name: string
  description?: string
  dataset_id: string
  questions: EvaluationQuestion[]
  question_count: number
  metadata: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface EvaluationSetSummary {
  id: string
  name: string
  description?: string
  dataset_id: string
  question_count: number
  metadata?: Record<string, any>
  created_at: string
}

export interface EvaluationSetCreateRequest {
  name: string
  description?: string
  dataset_id: string
  questions?: EvaluationQuestion[]
  metadata?: Record<string, any>
}

export interface EvaluationSetUpdateRequest {
  name?: string
  description?: string
  questions?: EvaluationQuestion[]
}

export interface EvaluationRunRequest {
  evaluation_set_id: string
  index_id: string
  k_values?: number[]
  async_processing?: boolean
}

export interface EvaluationRun {
  id: string
  evaluation_set_id: string
  index_id: string
  job_id?: string
  metrics: EvaluationMetrics
  detailed_results: Record<string, unknown>[]
  index_config_snapshot?: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface EvaluationRunSummary {
  id: string
  evaluation_set_id: string
  index_id: string
  metrics: EvaluationMetrics
  created_at: string
}

export interface EvaluationRunStartResponse {
  run_id: string
  job_id?: string
  status: string
  message: string
}

export interface EvaluationCompareRequest {
  evaluation_set_id: string
  index_ids: string[]
  k_values?: number[]
}

export interface EvaluationCompareResponse {
  evaluation_set_id: string
  results: Record<string, EvaluationMetrics>
  best_index_id?: string
  comparison_summary?: string
}

// ============== Jobs ==============

export interface Job {
  id: string
  job_type: JobType
  status: JobStatus
  target_id: string
  target_type: string
  started_at?: string
  completed_at?: string
  progress: number
  progress_message?: string
  result?: Record<string, unknown>
  error_message?: string
  parameters: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface JobSummary {
  id: string
  job_type: JobType
  status: JobStatus
  target_id: string
  target_type: string
  progress: number
  created_at: string
  completed_at?: string
}

export interface JobProgress {
  id: string
  status: JobStatus
  progress: number
  progress_message?: string
  is_complete: boolean
}

export interface JobCancelResponse {
  id: string
  status: JobStatus
  message: string
}
