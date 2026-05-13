# Design Decisions - Codebase Research Agent

This document outlines the architectural choices and technical trade-offs made during the development of the Codebase Research Agent.

## 1. Architecture Overview
The system is built as a modular Django application. It separates the **API layer** (Django REST Framework) from the **Agent logic** (Anthropic Claude 3.5).

### Why Local LLM (Ollama + Gemini via Cloud Code)?
Instead of a direct cloud-based API (Anthropic), I chose to implement the agent using the **gpt-oss:120b-cloud** model available through **Ollama**. 
- **Hybrid Infrastructure:** This model leverages the power of **Gemini** in a "cloud of Ollama" environment, connected via **Google Cloud Code**.
- **Performance:** With 120B parameters and a context window of 131k tokens, it provides superior reasoning for large codebases.
- **Privacy & Tooling:** It supports advanced capabilities like native JSON formatting and multi-step thinking, which we use to drive our code exploration tools.

## 2. Database Schema Rationale
The schema was designed to prioritize **traceability** and **reproducibility**.

- **Repository:** Centralizes metadata. We use a local caching strategy (cloning) to speed up analysis across sessions.
- **ResearchSession:** Encapsulates a single user intent.
- **AgentFinding:** This is the most critical model. Instead of just storing the final answer, we log every "thought" and "tool action" of the agent. 
    - **Rationale:** This allows developers to audit *why* the agent gave a specific answer and provides a historical context that can be reused in future sessions to reduce LLM costs.

### Trade-offs Considered:
- **JSON vs. Relational:** I chose to use a `JSONField` for tool inputs and outputs instead of separate relational tables for each tool. 
    - *Pro:* High flexibility for the agent to evolve its toolset without database migrations.
    - *Con:* Harder to run complex SQL queries on specific tool parameters (e.g., "finding all sessions that used grep on 'auth'").
- **Local Cloning vs. Virtual FS:** Cloning the repo locally is simpler for an MVP but consumes disk space.

### Scaling Strategy:
At scale, I would move from a local disk clone to an ephemeral volume or a virtual filesystem. The `AgentFinding` table would grow rapidly; I would implement a partitioning strategy by `session_id` or `repository_id` to maintain query performance. 

## 3. Tool Set Design
I implemented two categories of tools to satisfy the multi-step reasoning requirement:

### Code Exploration Tools
1. `list_files`: For structural discovery.
2. `read_file`: For deep analysis of specific logic.
3. `search_code`: Using `grep` for pattern matching across the entire repo.
4. `get_file_summary`: Leverages the LLM to summarize long files, preserving the agent's context window for actual reasoning.

### Database Interaction Tools (Agent-Driven)
Unlike a simple logging system, the agent now explicitly interacts with the database:
5. `save_finding`: Allows the agent to persist important notes during the research process.
6. `get_previous_findings`: Allows the agent to query the database for insights from past sessions on the same repository.
7. `list_past_sessions`: Gives the agent context on what questions have been asked previously.

**Architecture Rationale:** By making the database accessible to the agent as a tool, we transform the DB from a passive log into an **active memory**. This directly addresses the requirement for the agent to "check prior findings before re-exploring from scratch."

**Stopping Conditions:** The agent stops when it decides it has enough information (`end_turn`) or after a hard limit of 10 steps to prevent infinite loops and runaway costs.

## 4. Context & Latency Management
Large codebases cannot fit into a single prompt. 
- **Strategy:** The agent is instructed to use `list_files` and `search_code` to narrow down the scope.
- **Context Compression:** The addition of `get_file_summary` allows the agent to process large files without exhausting its token limit by requesting a condensed version first.
- **Persistence:** We only read the files the agent explicitly asks for, and we encourage the agent to reuse findings from the database to avoid redundant LLM calls.

## 5. What I would do differently with more time
1. **Vector Embeddings (Hybrid RAG):** Add a vector database (like ChromaDB or pgvector) to index the codebase initially. This would allow the agent to find relevant entry points faster than a simple `grep`.
2. **Task Queue (Celery):** Currently, the agent runs in a background thread. For production, I would use Celery with Redis to handle long-running analysis and retries.
3. **Advanced Code Parsing:** Integrate `tree-sitter` to allow the agent to ask for specific classes or methods instead of reading entire files, further saving tokens.
4. **Multi-Repo Support:** Allow the agent to cross-reference logic between different repositories.

## 6. AI Tool Usage
During this task, I used **Antigravity (Google Deepmind)** to:
- Scaffold the Django project and models.
- Implement the complex tool-calling loop and handle JSON parsing edge cases.
- Debug PostgreSQL connection issues and automate Docker setup.
- Perform security hardening (fixing Path Traversal issues identified by Snyk).

**What worked:** AI is exceptional at generating boilerplate for DRF and writing repetitive tool logic. It also acted as a real-time security auditor.
**What didn't work:** The AI sometimes struggled with the specificities of the local Ollama API format, requiring manual overrides and refined prompts to ensure JSON-only responses from the model.

## 7. Limitations & Known Issues
- **Single-Threaded Agent:** Currently, the agent blocks the background thread. In a high-concurrency environment, this would lead to worker exhaustion.
- **Disk Usage:** Repositories are cloned to the `repos/` directory and never deleted. A cleanup task (cron/celery) is needed for production.
- **Context Window:** While `get_file_summary` helps, very large files might still cause issues if the agent attempts to read them entirely.

*The architectural decisions and schema design were directed by the human lead, while the AI handled the boilerplate and implementation speed.*
