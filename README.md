# RAG Experimentation Platform

## Overview
This project is a sophisticated environment for benchmarking and tuning RAG (Retrieval-Augmented Generation) systems. 

**Methodology:** This platform was engineered using Claude Code. It serves as a demonstration of high-level architectural design and **AI orchestration**. Rather than focusing on manual syntax, this project showcases my ability to:
* **Drive autonomous agents** to implement complex, multi-service architectures.
* **Make strategic technology choices** - trade-off analysis between various frameworks.
* **Manage system integration** at a macro level, ensuring seamless communication between containerized services.

---

## System Architecture & Design Decisions

The platform is built on a modular, microservices-oriented architecture to allow for independent scaling and swapping of RAG components.

### 1. Hybrid Intelligence Backend (LlamaIndex)
I selected **LlamaIndex** as the core engine due to its superior abstraction for complex RAG pipelines. 
* **Design Goal:** Provide granular control over the data lifecycle—from ingestion to synthesis.
* **Capability:** Allows users to toggle between different retrieval strategies (e.g., recursive retrieval, metadata filtering) to find the optimal configuration for specific datasets.

### 2. Advanced Document Intelligence (DeepDoc/RAGflow)
A critical architectural decision was integrating an OCR-based parser adapted from the **RAGflow (DeepDoc)** framework.
* **The Problem:** Standard PDF parsers often destroy the context of tables and complex layouts.
* **The Solution:** I directed the implementation of a vision-based segmentation layer. This ensures that the relationship between text and tabular data is preserved, significantly increasing the accuracy of the downstream RAG process.

### 3. Data & Communication Layer
* **API Framework:** **FastAPI** was chosen for its asynchronous performance and robust OpenAPI documentation, serving as the "glue" between the backend logic and the user interface.
* **Storage Strategy:**
    * **Postgres:** Handles structured metadata and system state.
    * **Qdrant:** A dedicated vector store selected for its high-performance similarity search and support for complex payload filtering.

---

## The "Architect-Agent" Workflow
Building this project involved a rigorous process of **AI Steering**:

1. **Schema Design:** Defining the interaction patterns between the OCR parser, the backend and the Vector Store.
2. **Context Engineering:** Providing Claude Code with the high-level constraints and specific framework documentation to ensure compatibility between LlamaIndex and DeepDoc.
3. **Iterative Refinement:** Managing the "Agentic Loop" to debug cross-container networking and dependency conflicts within the Docker ecosystem.

---

## Key Features
* **Multi-format Ingestion:** Support for SQL databases (structured) and PDFs (unstructured).
* **Granular RAG Tuning:** Interface for adjusting chunk sizes, overlap, and similarity thresholds.
* **Fully Containerized:**