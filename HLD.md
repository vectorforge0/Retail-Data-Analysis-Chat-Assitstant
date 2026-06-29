# High-Level Design (HLD): Retail Data Analysis Chat Assistant

---

## 1. Architecture Diagram & Data Flow

This document details the architecture, design choices, and security boundaries of the Retail Data Analysis Chat Assistant.

### System Architecture Diagram

```mermaid
graph TD
    User(["Executive User"]) --> CLI["CLI Interface / Console"]
    
    subgraph "Input Processing Layer"
        CLI --> Guardrail["LLM Guardrail Node (Llama 3.1 via Ollama)"]
        Guardrail -- "Unsafe/Off-topic" --> Reject["Reject Prompt & Return Safe Message"]
    end
    
    subgraph "Core Agent Orchestration Layer"
        Guardrail -- "Safe Query" --> Agent["LangGraph ReAct Agent (Llama 3.1)"]
        Agent <--> Memory[("SQLite State Checkpointer (SqliteSaver)")]
    end
    
    subgraph "Tool Execution Layer"
        Agent -- "Retrieve Reference Examples" --> T1["tool: search_golden_records"]
        Agent -- "Execute Analytics Query" --> T2["tool: execute_bigquery"]
        Agent -- "Destructive Action" --> Oversight["Human-in-the-Loop CLI Approval"]
        Oversight -- "User Approves (y)" --> T3["tool: delete_reports / clear_history"]
        Oversight -- "User Denies (n)" --> InjectError["Inject Tool Denied Error Message"]
    end
    
    subgraph "Data & Security Boundaries"
        T1 <--> KB[("Golden KB (JSON / Vector DB)")]
        T2 <--> BQ[("Google Cloud BigQuery")]
        T2 --> DropPII["Deterministic Column Redaction (email, phone)"]
        T3 <--> DB[("Saved Reports DB")]
    end
    
    Agent -->|Synthesized Report| RegexSanitize["Post-Processing Regex Sanitizer (Output Safety Valve)"]
    RegexSanitize -->|Sanitized Text Output| CLI
    
    subgraph "Auth Gateway"
        CLI --> PKCE["Pure Python PKCE OAuth Receiver (Port 8085 / Copy-Paste Fallback)"]
        PKCE --> GCPAuth["GCP Application Default Credentials (ADC)"]
        GCPAuth <--> BQ
    end
```

### Chosen Components & Technologies
*   **LangGraph:** Orchestrates the multi-step agent flow. Selected because it provides cyclic graph execution (ReAct loops), state preservation, and native support for human-in-the-loop state interruptions before executing destructive tools.
*   **Ollama / Llama 3.1 (Prototype):** Runs the reasoning and guardrail models inside local containers, avoiding external token cost overhead during development.
*   **Vertex AI / Gemini (Production):** The target production LLM due to its massive context window, low latency, and native enterprise-grade security integrations inside GCP.
*   **Google Cloud BigQuery:** Serves as the analytics data warehouse containing the retail dataset (`bigquery-public-data.thelook_ecommerce`). Optimized for heavy aggregation queries.
*   **PostgresSaver (Production Session DB):** Used for session checkpoint storage to persist conversation histories across long sessions.
*   **Vector Database (Pinecone / Chroma - Production KB):** Performs semantic search over the Golden Records database to retrieve relevant reference Question-to-SQL trios.
*   **Redis (Production Cache):** Caches active persona templates and dynamic prompt instructions to speed up initial reasoning nodes.

---

## 2. Detailed Technical Explanation

### A. Reasoning for Chosen Services, LLM Models & Frameworks
*   **State Management (LangGraph):** Unlike linear chain frameworks (e.g., standard LangChain chains), LangGraph structures the agent as a state machine. This allows the agent to self-correct SQL syntax errors by returning them as state messages and looping back to write a corrected query.
*   **PKCE OAuth Client (Pure Python):** The containerized authentication flow does not require host-level `gcloud` tools. By running a background HTTP server on port 8085 inside the container, we execute the modern PKCE OAuth flow. If ports are not exposed, a console fallback allows copying and pasting the failed redirect URL, parsing the code query parameter directly in Python.
*   **Safety Isolation:** Running both deterministic PII header drop filters (`pandas.DataFrame.drop`) and regex output masking guarantees that customer PII never enters the model context or gets displayed to the CLI.

### B. Component Data Flow
1.  **Authorization:** On startup, the CLI checks for GCP credentials. If missing, it starts a local background server on port 8085, prints the Google Sign-In URL, and handles redirect/manual copy-paste input to register a token.
2.  **User Input:** The executive enters a retail question (e.g., *"What is the total revenue by month?"*).
3.  **Safety Guardrail:** The prompt is analyzed in the LLM Guardrail node. Off-topic, malicious, or explicit PII requests are rejected, halting execution immediately.
4.  **ReAct Agent Node:** Safe queries are passed to the agent. The agent reviews the available tools and determines the next step.
5.  **Trio Retrieval:** The agent calls `search_golden_records` to retrieve relevant reference templates, adding them as few-shot context.
6.  **SQL Generation & BigQuery Run:** The agent writes the BigQuery SQL query. It passes it to `execute_bigquery`, which runs a dry-run check. If dry-run succeeds, it retrieves the results.
7.  **PII Header Redaction:** The BigQuery tool intercepts the resulting DataFrame and drops any columns matching `email`, `phone`, or location metrics before serializing the data back to the LLM.
8.  **Report Synthesis:** The LLM reads the safe database summary, synthesizes an executive bulleted report, and writes it to the state.
9.  **Regex Output Sanitizer:** Before the text is outputted to the CLI, it passes through a regex replacement pipeline to mask any residual email or phone-like patterns, ensuring final compliance.

### C. Error Handling and Fallback Strategies (Resilience Policies)
*   **Failure Detection Policy:** Captures BigQuery errors (`GoogleAPIError`), tool parameter validation errors (Pydantic schema failures), API timeout events, and empty dataframe results.
*   **Recovery Policy:** If a query fails, the error message is fed back to the LLM as a `ToolMessage`. The agent reviews the error (e.g., column mismatch), self-corrects the SQL syntax, and retries (capped at 3 attempts). External API requests use exponential backoff via `tenacity` and fallback routing to secondary LLMs.
*   **State Auto-Recovery:** Proactively executes a state-repair routine on session start. This identifies any unresponded tool calls from previous interrupted sessions and injects synthetic failure responses to heal the LangGraph checkpointer state, preventing `INVALID_CHAT_HISTORY` loops.
*   **Degradation Policy:** If BigQuery is completely down, the tool returns a clean fallback notice explaining that live metrics are unavailable but the agent is still ready to help with database schemas, query logic, or static reports.
*   **Protection Policy:** Restricts execution to **5 steps** per prompt to prevent infinite tool loops. Query budgets (`maximum_bytes_billed`) prevent runaway costs.

### D. Setup Instructions and Example Run
Setup instructions, Docker Compose procedures, and execution steps are documented in detail inside [README_SETUP.md].

---

## 3. How the 8 Core Requirements are Solved

### 1. Hybrid Intelligence
*   **Solution:** Solved via the `search_golden_records` tool, which performs token-overlap similarity scoring against [golden_records.json] to retrieve analyst-verified query structures. It incorporates stop-word filtering (removing 40+ common English noise words) and a positive scoring threshold (score > 0) to avoid injecting irrelevant context.
*   **Production Path:** Migrates to a vector store (e.g., Pinecone) where embeddings are generated for intents, retrieving the top-K records dynamically based on cosine similarity thresholds.

### 2. Safety & PII Masking
*   **Solution:** Solved via a two-layer security model:
    1.  *Data Redaction (Tool level):* [bigquery.py] inspects column names and drops PII fields (`email`, `phone`, `street`, `postal`, `latitude`, `longitude`, `geom`) using Pandas. Note that customer `first_name` and `last_name` are explicitly excluded from masking per product requirements.
    2.  *Output Sanitization (Render level):* [main.py] runs regex-based filtering over the final text output to mask any email or phone-pattern occurrences.

### 3. High-Stakes Oversight (Destructive Ops)
*   **Solution:** Configured in `graph.py` with `interrupt_before=["tools"]`. When the agent requests a destructive tool call (`delete_reports`, `clear_user_history`), the state pauses. The CLI loop intercepts this, displays an approval prompt `(y/n)`, and either resumes the tool execution or injects a user-denied error message based on selection.

### 4. Continuous Improvement (Memory Architecture)
*   **Solution:** Outlines a 3-layer hierarchy (Short-term thread saver, semantic user preference DB, episodic query cache) governed by strict write/retrieval filters, automatic aging decay policies, and tenant-id scoped namespaces to block cross-user data leakage.

### 5. Resilience & Graceful Error Handling
*   **Solution:** Implements a policy-driven resilience model containing Failure Detection signals, LLM Self-Correction loops, exponential backoff retries, service degradation fallbacks, state auto-recovery, and execution safety budgets (5-step caps).

### 6. Quality Assurance
*   **Solution:** Before deployment, queries are run against a golden dataset (100 sample prompts). The system executes the generated SQL and calculates an **Exact Match (EM)** score comparing the returned dataframes to ensure intent-translation accuracy.

### 7. Observability
*   **Solution:** Traces step-level tokens, latency, and status utilizing unique request `Correlation-IDs`. Integrates with OpenTelemetry/LangSmith to log prompt context, retrieved documents, and tool payloads for production replays and diagnostics.

### 8. Agility & Dynamic Persona Management
*   **Solution:** Decouples persona prompts from code files. In production, system prompts are fetched from a Postgres database table or headless CMS (like Strapi) managed by non-technical product managers, invalidating a Redis cache on change without requiring code commits or redeployment.