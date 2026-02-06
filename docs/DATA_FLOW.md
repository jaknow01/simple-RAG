# Data Flow Documentation

This document explains how data flows through the Simple RAG system for all major operations.

## Table of Contents
- [Document Upload & Parsing](#document-upload--parsing)
- [Index Building](#index-building)
- [Query Execution](#query-execution)
- [Evaluation Workflow](#evaluation-workflow)
- [Configuration Management](#configuration-management)
- [Job Processing](#job-processing)

## Document Upload & Parsing

### Phase 1: Document Upload

```
┌──────────────────────────────────────────────────────────────┐
│ User Action: Upload file to dataset                          │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Frontend: POST /api/v1/documents/upload/{dataset_id}         │
│  - File object                                               │
│  - Dataset ID                                                │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Backend: Upload Handler                                       │
│  1. Verify dataset exists                                     │
│  2. Read file content                                         │
│  3. Compute SHA-256 hash                                     │
│  4. Check for duplicate (same hash in dataset)               │
└────────────────────┬─────────────────────────────────────────┘
                     │
                     ├─ Duplicate Found ──▶ Return existing document
                     │
                     └─ New Document ──▶ Continue
                                          │
┌────────────────────▼─────────────────────────────────────────┐
│ 5. Generate unique filename                                   │
│    Format: {uuid}_{original_filename}                        │
│    Example: a1b2c3d4-..._report.pdf                         │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 6. Store file on disk                                         │
│    Path: data/uploads/{dataset_id}/{unique_filename}         │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 7. Create document record in PostgreSQL                      │
│    {                                                          │
│      id: uuid,                                               │
│      dataset_id: uuid,                                       │
│      filename: "report.pdf",                                 │
│      storage_path: "data/uploads/...",                       │
│      content_hash: "sha256...",                              │
│      document_type: "pdf",                                   │
│      status: "PENDING",                                      │
│      size_bytes: 1234567                                     │
│    }                                                          │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 8. Return document metadata to frontend                      │
└──────────────────────────────────────────────────────────────┘
```

### Phase 2: Document Parsing

**Option A: Manual Trigger**
```
User clicks "Parse" button on document
  ↓
POST /api/v1/documents/{document_id}/parse
  ↓
Job created with type: DOCUMENT_PARSE
  ↓
Continue to Job Processing
```

**Option B: Auto-parse on Upload**
```
After document upload completes
  ↓
Auto-trigger parse job
  ↓
Continue to Job Processing
```

### Document Parsing Job Flow

```
┌──────────────────────────────────────────────────────────────┐
│ Job: DOCUMENT_PARSE                                           │
│  Parameters:                                                  │
│   - document_id                                               │
│   - document_type                                             │
│   - storage_path                                              │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 1. Update document status: PENDING → PROCESSING               │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 2. Select appropriate reader                                  │
│    - PDF → PDFReader or ParserServicePDFReader               │
│    - DOCX → DocxReader                                        │
│    - TXT → SimpleDirectoryReader                             │
│    - CSV → CSVReader                                          │
│    - JSON → JSONReader                                        │
│    - HTML → HTMLTagRemoveReader                              │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 3. Parse document                                             │
│                                                               │
│ Built-in Reader Path:                                        │
│  ├─ Open file                                                │
│  ├─ Extract text                                             │
│  └─ Create Document objects                                  │
│                                                               │
│ Parser Service Path:                                         │
│  ├─ Read file bytes                                          │
│  ├─ POST to parser service (port 8000)                      │
│  ├─ Service performs OCR + layout analysis                  │
│  ├─ Returns structured chunks with metadata                 │
│  └─ Convert to Document objects                             │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 4. Save parsed content (optional cache)                      │
│    Path: data/parsed/{document_id}.json                     │
│    Format: {                                                 │
│      document_id: uuid,                                      │
│      filename: "report.pdf",                                 │
│      page_count: 10,                                         │
│      chunks: [                                               │
│        {text: "...", metadata: {...}},                      │
│        ...                                                   │
│      ]                                                       │
│    }                                                         │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 5. Update document record                                     │
│    status: PROCESSING → READY                                │
│    parsed_content_path: "data/parsed/..."                   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 6. Job completes: SUCCEEDED                                   │
└──────────────────────────────────────────────────────────────┘
```

## Index Building

### Index Creation Flow

```
┌──────────────────────────────────────────────────────────────┐
│ User Action: Create index                                     │
│  - Select dataset                                             │
│  - Select configuration                                       │
│  - Provide name                                               │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Frontend: POST /api/v1/indexes                                │
│  {                                                            │
│    name: "My Index",                                         │
│    dataset_id: uuid,                                         │
│    config_id: uuid                                           │
│  }                                                            │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Backend: Index Creation Handler                               │
│  1. Verify dataset exists and has documents                  │
│  2. Verify configuration exists                              │
│  3. Load configuration snapshot (freeze it)                  │
│  4. Generate unique collection name                          │
│     Format: index_{index_id}                                 │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 5. Create index record in PostgreSQL                         │
│    {                                                          │
│      id: uuid,                                               │
│      dataset_id: uuid,                                       │
│      config_id: uuid,                                        │
│      config_snapshot: {...},  // Frozen config              │
│      status: "PENDING",                                      │
│      collection_name: "index_...",                          │
│      chunk_count: 0,                                         │
│      vector_dimension: null                                  │
│    }                                                          │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ 6. Return index metadata to frontend                         │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ User clicks "Build Index" button                             │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Frontend: POST /api/v1/indexes/{id}/build                    │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Backend: Create INDEX_BUILD job                              │
│  Update index status: PENDING → BUILDING                     │
│  Submit job to queue                                          │
└──────────────────────────────────────────────────────────────┘
```

### Index Building Job Flow

```
┌──────────────────────────────────────────────────────────────┐
│ Job: INDEX_BUILD                                              │
│  Parameters:                                                  │
│   - index_id                                                  │
│   - dataset_id                                                │
│   - config (frozen snapshot)                                  │
│   - documents_info (list of document metadata)               │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 1: Initialize Embedding Model (0-10%)                   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ From config: provider, model_name, dimensions        │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ Create embedding model instance                      │   │
│  │  - OpenAI: OpenAIEmbedding(model="...")             │   │
│  │  - Google: GeminiEmbedding(model="...")             │   │
│  │  - HuggingFace: HuggingFaceEmbedding(model="...")   │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ Detect vector dimensions                             │   │
│  │  - Try embed_model.embed_dim                         │   │
│  │  - Fallback: Test embedding                          │   │
│  │  - Store dimension for Qdrant collection            │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 2: Create Qdrant Collection (10-15%)                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Collection name: index_{index_id}                    │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ Configure collection:                                │   │
│  │  - Vector size: detected dimension                   │   │
│  │  - Distance: COSINE                                   │   │
│  │  - Enable hybrid: if mode == "hybrid"               │   │
│  │  - Sparse vectors: BM25 indices                     │   │
│  ├──────────────────────────────────────────────────────┤   │
│  │ Delete existing collection if present                │   │
│  │ Create fresh collection                              │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 3: Load & Parse Documents (15-75%)                      │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ For each document in dataset:                        │   │
│  │                                                       │   │
│  │ 3a. Load Document (Progress: 15 + i/N * 60%)       │   │
│  │     ├─ Check parsed content cache                   │   │
│  │     │   Found: Load from data/parsed/              │   │
│  │     │   Missing: Parse using reader                │   │
│  │     └─ Extract text + metadata                      │   │
│  │                                                       │   │
│  │ 3b. Apply Chunking Strategy                         │   │
│  │     ├─ Token: SentenceSplitter(chunk_size)          │   │
│  │     ├─ Sentence: SentenceSplitter()                 │   │
│  │     ├─ Semantic: SemanticSplitter(threshold)        │   │
│  │     └─ Fixed: FixedSplitter(chunk_size)             │   │
│  │                                                       │   │
│  │ 3c. Create Text Nodes                               │   │
│  │     └─ LlamaIndex TextNode objects with metadata   │   │
│  │        {                                             │   │
│  │          text: "chunk content",                     │   │
│  │          metadata: {                                 │   │
│  │            document_id: uuid,                       │   │
│  │            source: "filename.pdf",                  │   │
│  │            chunk_index: 0,                          │   │
│  │            page_number: 1,                          │   │
│  │            ...                                       │   │
│  │          }                                           │   │
│  │        }                                             │   │
│  │                                                       │   │
│  │ 3d. Filter Empty Chunks                             │   │
│  │     └─ Remove nodes with empty/whitespace text     │   │
│  │                                                       │   │
│  │ 3e. Collect All Nodes                               │   │
│  │     └─ Append to all_nodes list                    │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  Progress callbacks at 15%, 20%, 25%, ..., 75%              │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 4: Build Vector Index (75-100%)                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ 4a. Create VectorStoreIndex (75-95%)                │   │
│  │     ├─ LlamaIndex VectorStoreIndex.from_documents() │   │
│  │     ├─ Automatically generates embeddings           │   │
│  │     │   - Batches nodes (default: 100)              │   │
│  │     │   - Calls embedding model for each batch     │   │
│  │     │   - Attaches embeddings to nodes              │   │
│  │     └─ Inserts into Qdrant collection              │   │
│  │                                                       │   │
│  │ 4b. Generate Sparse Vectors (if hybrid) (95%)       │   │
│  │     ├─ Extract all chunk texts                      │   │
│  │     ├─ Compute BM25 weights                         │   │
│  │     │   - Term frequency                             │   │
│  │     │   - Inverse document frequency                │   │
│  │     └─ Create sparse vector indices                │   │
│  │                                                       │   │
│  │ 4c. Store in Qdrant                                 │   │
│  │     └─ Upsert points with dense + sparse vectors   │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 5: Update Index Record (100%)                           │
│  ├─ chunk_count: total chunks indexed                       │
│  ├─ vector_dimension: embedding dimension                   │
│  └─ status: BUILDING → READY                                │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Job completes: SUCCEEDED                                      │
│  Result: {                                                    │
│    chunk_count: 1234,                                        │
│    vector_dimension: 1536                                    │
│  }                                                            │
└──────────────────────────────────────────────────────────────┘
```

### Data Stored in Qdrant

```
Qdrant Point Structure:
{
  "id": "550e8400-e29b-41d4-a716-446655440000",  // UUID
  "vector": {
    "dense": [0.123, -0.456, 0.789, ...],        // 1536 dims
    "sparse": {                                    // BM25
      "indices": [1, 45, 123, 567],
      "values": [0.8, 0.6, 0.4, 0.2]
    }
  },
  "payload": {
    "text": "Apple's revenue grew 15% year over year...",
    "document_id": "a1b2c3d4-...",
    "source": "2023 Q1 AAPL.pdf",
    "chunk_index": 5,
    "page_number": 3,
    "chunk_type": "text",
    "token_count": 150
  }
}
```

## Query Execution

### Query Flow

```
┌──────────────────────────────────────────────────────────────┐
│ User Action: Submit query                                     │
│  - Enter question in chat                                     │
│  - Select index                                               │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Frontend: POST /api/v1/query                                  │
│  {                                                            │
│    index_id: uuid,                                           │
│    query: "What was Apple's revenue in 2023?",              │
│    top_k: 5,                                                 │
│    temperature: 0.1,                                         │
│    config_override: {...}  // Optional                      │
│  }                                                            │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Backend: Query Handler                                        │
│  1. Validate index exists and is READY                       │
│  2. Load index metadata                                       │
│  3. Load config snapshot (or use override)                   │
│  4. Pass to QueryService                                      │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ QueryService.query()                                          │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Step 1: Load Index from Qdrant                       │   │
│  │  ├─ Connect to collection: index_{index_id}          │   │
│  │  ├─ Load embedding model from config                 │   │
│  │  └─ Create VectorStoreIndex instance                 │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 2: Create Retriever                                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Based on config.retrieval.mode:                       │   │
│  │                                                       │   │
│  │ DENSE:                                                │   │
│  │  └─ VectorStoreIndex.as_retriever(                  │   │
│  │       similarity_top_k=top_k                         │   │
│  │     )                                                 │   │
│  │                                                       │   │
│  │ SPARSE:                                               │   │
│  │  └─ BM25Retriever(                                   │   │
│  │       nodes=all_nodes,                               │   │
│  │       similarity_top_k=top_k                         │   │
│  │     )                                                 │   │
│  │                                                       │   │
│  │ HYBRID:                                               │   │
│  │  └─ Qdrant native hybrid search                     │   │
│  │     - Dense + Sparse fusion                          │   │
│  │     - Alpha weight: config.retrieval.alpha          │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 3: Execute Retrieval                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ retriever.retrieve(query)                            │   │
│  │                                                       │   │
│  │ Dense Retrieval:                                     │   │
│  │  ├─ Generate query embedding                         │   │
│  │  ├─ Search Qdrant for similar vectors               │   │
│  │  ├─ Compute cosine similarity                        │   │
│  │  └─ Return top-k by similarity score                │   │
│  │                                                       │   │
│  │ Sparse Retrieval:                                    │   │
│  │  ├─ Tokenize query                                   │   │
│  │  ├─ Compute BM25 scores                              │   │
│  │  └─ Return top-k by BM25 score                      │   │
│  │                                                       │   │
│  │ Hybrid Retrieval:                                    │   │
│  │  ├─ Execute both dense and sparse                   │   │
│  │  ├─ Fuse results with alpha weight                  │   │
│  │  │   score = alpha * dense + (1-alpha) * sparse   │   │
│  │  └─ Return top-k by fused score                     │   │
│  │                                                       │   │
│  │ Result: List[NodeWithScore]                         │   │
│  │  [{                                                  │   │
│  │    node: TextNode(text="...", metadata={...}),     │   │
│  │    score: 0.876                                     │   │
│  │  }, ...]                                             │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 4: Reranking (Optional)                                 │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ If config.retrieval.rerank_model is set:             │   │
│  │                                                       │   │
│  │ Cohere Reranker:                                     │   │
│  │  ├─ Send query + nodes to Cohere API                │   │
│  │  ├─ Receive relevance scores                         │   │
│  │  └─ Re-sort by new scores                           │   │
│  │                                                       │   │
│  │ Cross-Encoder:                                       │   │
│  │  ├─ Load cross-encoder model                         │   │
│  │  ├─ Score each (query, passage) pair                │   │
│  │  └─ Re-sort by cross-encoder scores                 │   │
│  │                                                       │   │
│  │ LLM Reranker:                                        │   │
│  │  ├─ Send query + nodes to LLM                       │   │
│  │  ├─ Ask LLM to score relevance 1-10                 │   │
│  │  └─ Re-sort by LLM scores                           │   │
│  │                                                       │   │
│  │ Result: Re-ranked List[NodeWithScore]               │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 5: Answer Generation                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Build Context:                                        │   │
│  │  ├─ Extract text from top nodes                      │   │
│  │  └─ Format: "Context 1: ...\nContext 2: ..."       │   │
│  │                                                       │   │
│  │ Build Prompt:                                        │   │
│  │  ├─ System message                                   │   │
│  │  ├─ Context passages                                 │   │
│  │  └─ User question                                    │   │
│  │                                                       │   │
│  │ Call LLM:                                            │   │
│  │  ├─ Send prompt to LLM (GPT-4, Gemini, Claude)     │   │
│  │  ├─ Use config.llm.temperature                      │   │
│  │  ├─ Use config.llm.max_tokens                       │   │
│  │  └─ Receive generated answer                        │   │
│  │                                                       │   │
│  │ Extract Sources:                                     │   │
│  │  └─ Map nodes to source documents                   │   │
│  │     [{                                               │   │
│  │       document_id: uuid,                            │   │
│  │       filename: "2023 Q1 AAPL.pdf",                │   │
│  │       page: 3,                                       │   │
│  │       score: 0.876                                   │   │
│  │     }, ...]                                          │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Step 6: Return Result                                        │
│  {                                                            │
│    answer: "Apple's revenue in 2023 Q1 was $117B...",      │
│    sources: [                                                │
│      {                                                       │
│        document_id: uuid,                                   │
│        filename: "2023 Q1 AAPL.pdf",                       │
│        text: "Revenue: $117.154 billion...",              │
│        score: 0.876,                                        │
│        metadata: {...}                                      │
│      },                                                      │
│      ...                                                     │
│    ],                                                        │
│    query: "What was Apple's revenue in 2023?",            │
│    retrieval_mode: "hybrid",                               │
│    latency_ms: 2341                                         │
│  }                                                           │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Frontend: Display Result                                     │
│  - Show generated answer                                     │
│  - Display source citations                                  │
│  - Allow user to expand/view full contexts                  │
└──────────────────────────────────────────────────────────────┘
```

## Evaluation Workflow

### Creating an Evaluation Set

```
┌──────────────────────────────────────────────────────────────┐
│ User Action: Create evaluation set                           │
│  Option 1: Manual entry                                      │
│  Option 2: Upload JSON file                                  │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Manual Entry Path                                             │
│  - Add questions one by one                                   │
│  - Specify expected sources for each                         │
│  - Optionally add expected answer                            │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ JSON Upload Path                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Standard Format:                                      │   │
│  │ {                                                     │   │
│  │   "questions": [                                      │   │
│  │     {                                                 │   │
│  │       "question": "What is revenue?",                │   │
│  │       "expected_sources": ["doc1.pdf", "doc2.pdf"], │   │
│  │       "expected_answer": "Revenue was $100M"        │   │
│  │     }                                                 │   │
│  │   ]                                                   │   │
│  │ }                                                     │   │
│  │                                                       │   │
│  │ RAG Dataset Format:                                  │   │
│  │ {                                                     │   │
│  │   "examples": [                                       │   │
│  │     {                                                 │   │
│  │       "query": "What is revenue?",                   │   │
│  │       "reference_answer": "... SOURCE(S): doc1.pdf" │   │
│  │     }                                                 │   │
│  │   ]                                                   │   │
│  │ }                                                     │   │
│  │                                                       │   │
│  │ Backend detects format and converts:                │   │
│  │  ├─ Extract query/question                           │   │
│  │  ├─ Extract expected sources from answer            │   │
│  │  │   Pattern: SOURCE(S): file1.pdf, file2.pdf      │   │
│  │  └─ Create EvaluationQuestion objects               │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Backend: Store Evaluation Set                                │
│  {                                                            │
│    id: uuid,                                                 │
│    dataset_id: uuid,                                         │
│    name: "Q1 Earnings Eval",                                │
│    questions: [                                              │
│      {                                                       │
│        question: "...",                                      │
│        expected_sources: ["doc1.pdf", "doc2.pdf"],         │
│        expected_answer: "..."                               │
│      },                                                      │
│      ...                                                     │
│    ]                                                         │
│  }                                                           │
└──────────────────────────────────────────────────────────────┘
```

### Running an Evaluation

```
┌──────────────────────────────────────────────────────────────┐
│ User Action: Run evaluation                                   │
│  - Select evaluation set                                      │
│  - Select index to evaluate                                   │
│  - Choose k values (default: 3, 5, 10)                       │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Frontend: POST /api/v1/evaluations/run                       │
│  {                                                            │
│    evaluation_set_id: uuid,                                  │
│    index_id: uuid,                                           │
│    k_values: [3, 5, 10],                                     │
│    async_processing: true                                    │
│  }                                                            │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Backend: Create EVALUATION_RUN job                           │
│  1. Create evaluation run record (empty metrics)             │
│  2. Create job record                                         │
│  3. Submit to job queue                                       │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Evaluation Job Execution                                      │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ For each question in evaluation set:                 │   │
│  │                                                       │   │
│  │ Step 1: Execute Retrieval (0-90% progress)          │   │
│  │  ├─ Load index                                       │   │
│  │  ├─ Configure retrieval with max_k=max(k_values)   │   │
│  │  ├─ Execute query (retrieval only, no generation)  │   │
│  │  └─ Record retrieved chunks with scores             │   │
│  │                                                       │   │
│  │ Step 2: Generate Answer (for similarity)            │   │
│  │  ├─ Build context from retrieved chunks            │   │
│  │  ├─ Call LLM to generate answer                    │   │
│  │  └─ Store generated answer                          │   │
│  │                                                       │   │
│  │ Step 3: Extract Retrieved Sources                   │   │
│  │  ├─ From each retrieved node:                       │   │
│  │  │   └─ Extract source filename from metadata      │   │
│  │  │      Priority: source > filename > document_id  │   │
│  │  └─ List: ["2023 Q1 AAPL.pdf", "2023 Q2 AAPL.pdf"]│   │
│  │                                                       │   │
│  │ Step 4: Match Sources                               │   │
│  │  ├─ expected = set(question.expected_sources)      │   │
│  │  ├─ retrieved = set(extracted_sources)             │   │
│  │  └─ matched = expected ∩ retrieved                 │   │
│  │                                                       │   │
│  │ Step 5: Compute Per-Question Metrics                │   │
│  │  ├─ Recall = |matched| / |expected|                │   │
│  │  ├─ Hit = 1 if |matched| > 0 else 0                │   │
│  │  ├─ MRR = 1 / rank(first_match) or 0               │   │
│  │  └─ Latency = query execution time                  │   │
│  │                                                       │   │
│  │ Step 6: Compute Answer Similarity (if expected)     │   │
│  │  ├─ Generate embeddings for both answers           │   │
│  │  ├─ Compute cosine similarity                       │   │
│  │  └─ Store similarity score (0.0 to 1.0)            │   │
│  │                                                       │   │
│  │ Store Question Result:                              │   │
│  │  {                                                   │   │
│  │    question: "...",                                 │   │
│  │    expected_sources: ["doc1.pdf", "doc2.pdf"],    │   │
│  │    retrieved_sources: ["doc2.pdf", "doc3.pdf"],   │   │
│  │    matched_sources: ["doc2.pdf"],                  │   │
│  │    recall: 0.5,                                     │   │
│  │    is_hit: true,                                    │   │
│  │    reciprocal_rank: 0.5,                           │   │
│  │    answer_similarity: 0.93,                        │   │
│  │    latency_ms: 1234                                 │   │
│  │  }                                                   │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Aggregate Metrics (90-100% progress)                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ For each k in k_values:                               │   │
│  │                                                       │   │
│  │  Recall@k:                                           │   │
│  │   └─ Average recall considering top-k results       │   │
│  │                                                       │   │
│  │  HitRate@k:                                          │   │
│  │   └─ Proportion of queries with ≥1 match in top-k  │   │
│  │                                                       │   │
│  │ MRR (across all questions):                          │   │
│  │  └─ Average reciprocal rank                         │   │
│  │                                                       │   │
│  │ Answer Similarity (if applicable):                  │   │
│  │  ├─ avg_answer_similarity                           │   │
│  │  ├─ min_answer_similarity                           │   │
│  │  └─ max_answer_similarity                           │   │
│  │                                                       │   │
│  │ Latency:                                             │   │
│  │  └─ avg_latency_ms                                  │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Store Evaluation Results                                     │
│  {                                                            │
│    evaluation_run_id: uuid,                                  │
│    evaluation_set_id: uuid,                                  │
│    index_id: uuid,                                           │
│    metrics: {                                                │
│      recall_at_3: 0.45,                                     │
│      recall_at_5: 0.67,                                     │
│      recall_at_10: 0.89,                                    │
│      hit_rate_at_3: 0.78,                                   │
│      hit_rate_at_5: 0.92,                                   │
│      hit_rate_at_10: 0.98,                                  │
│      mrr: 0.73,                                             │
│      avg_latency_ms: 1456,                                  │
│      avg_answer_similarity: 0.91,                          │
│      total_queries: 50                                      │
│    },                                                        │
│    detailed_results: [                                      │
│      { /* per-question results */ },                       │
│      ...                                                     │
│    ],                                                        │
│    config_snapshot: { /* frozen config */ }                │
│  }                                                           │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Job completes: SUCCEEDED                                      │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Frontend: Display Results                                    │
│  - Show aggregate metrics dashboard                          │
│  - Display per-question breakdown                            │
│  - Enable comparison with other runs                         │
└──────────────────────────────────────────────────────────────┘
```

## Configuration Management

### Configuration Lifecycle

```
┌──────────────────────────────────────────────────────────────┐
│ Create Configuration                                          │
│  - Set all RAG parameters                                     │
│  - Status: is_mutable = true                                 │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Use Configuration                                             │
│  - User creates index with this config                       │
│  - Config snapshot taken and frozen                          │
│  - Original config: is_mutable = false (locked)             │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Future Changes                                                │
│  - Cannot modify locked config                               │
│  - Must clone and create new version                         │
│  - Ensures reproducibility                                   │
└──────────────────────────────────────────────────────────────┘
```

### Configuration Snapshot

When an index is created, the configuration is **frozen**:

```python
# At index creation time
config_snapshot = config.model_dump()

# Stored with index
index.config_snapshot = {
  "chunking": {
    "strategy": "token",
    "chunk_size": 1000,
    "chunk_overlap": 100
  },
  "embedding": {
    "provider": "openai",
    "model_name": "text-embedding-3-small",
    "dimensions": 1536
  },
  "retrieval": {
    "mode": "hybrid",
    "top_k": 5,
    "alpha": 0.5
  },
  "llm": {
    "provider": "openai",
    "model_name": "gpt-4o-mini",
    "temperature": 0.1,
    "max_tokens": 1024
  }
}
```

This ensures:
- **Reproducibility** - Same config always produces same results
- **Traceability** - Know exactly what settings were used
- **Comparison** - Fair comparison between different configs

## Job Processing

### Job Queue Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ Job Submission                                                │
│  1. Create job record in database (status: PENDING)          │
│  2. Call job_runner.submit_job(...)                          │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Job Runner                                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Semaphore-based concurrency control                  │   │
│  │  - Max 5 concurrent jobs (configurable)              │   │
│  │  - Async task creation with asyncio                  │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  async def submit_job(                                       │
│      job_id: UUID,                                           │
│      job_type: JobType,                                      │
│      job_func: Callable,                                     │
│      on_start: Callback,                                     │
│      on_progress: Callback,                                  │
│      on_complete: Callback,                                  │
│      on_error: Callback,                                     │
│      **kwargs                                                │
│  ):                                                           │
│      async with self.semaphore:  # Wait for slot            │
│          await on_start()                                    │
│          try:                                                │
│              result = await job_func(**kwargs)              │
│              await on_complete(result)                       │
│          except Exception as e:                              │
│              await on_error(str(e), traceback)              │
└────────────────────┬─────────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────────┐
│ Job Execution                                                 │
│  - Job handler function runs                                 │
│  - Calls on_progress() periodically                          │
│  - Updates job record in database                            │
└────────────────────┬─────────────────────────────────────────┘
                     │
                     ├─ Success ──▶ on_complete(result)
                     │               └─ Job status: SUCCEEDED
                     │
                     └─ Error ──▶ on_error(msg, traceback)
                                   └─ Job status: FAILED
```

### Job Status Updates

```
Progress Callback Flow:

Job Handler
    │
    ├─ 10% ──▶ on_progress(10, "Loading documents")
    │            └─ UPDATE jobs SET progress=10, progress_message='...'
    │
    ├─ 50% ──▶ on_progress(50, "Generating embeddings")
    │            └─ UPDATE jobs SET progress=50, progress_message='...'
    │
    └─ 100% ──▶ on_complete(result)
                 └─ UPDATE jobs SET
                      status='SUCCEEDED',
                      progress=100,
                      result={...},
                      completed_at=now()
```

### Frontend Job Monitoring

```
Frontend Poll Loop:

1. User triggers job (index build, evaluation, etc.)
2. Job ID returned immediately
3. Frontend polls GET /api/v1/jobs/{job_id}
   - Every 1-2 seconds while job is RUNNING
   - Displays progress bar with progress_message
   - Shows current progress percentage

4. Job completes
   - Status changes to SUCCEEDED or FAILED
   - Frontend stops polling
   - Displays result or error message
   - Invalidates related queries to refresh data
```

## Summary

This data flow documentation covers the complete lifecycle of data through the Simple RAG system:

1. **Document Upload & Parsing** - From file upload to searchable text
2. **Index Building** - From documents to vector embeddings in Qdrant
3. **Query Execution** - From user question to generated answer with sources
4. **Evaluation** - From test questions to performance metrics
5. **Configuration Management** - How settings are managed and frozen
6. **Job Processing** - How background tasks are queued and executed

Each flow shows the complete path data takes through the system, including:
- User actions and API calls
- Backend processing steps
- Database operations
- Service interactions
- Progress tracking
- Error handling

Understanding these flows is essential for:
- Troubleshooting issues
- Optimizing performance
- Extending functionality
- Debugging problems
- System monitoring
