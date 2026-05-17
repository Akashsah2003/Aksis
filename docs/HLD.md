# Aksis — Updated High Level Design (HLD v2)

## Local-First Lightweight AI Runtime Platform

---

# 1. Vision

Aksis is a:

```text id="akhld1"
local-first
session-oriented
lightweight AI runtime platform
```

designed for:

* coding workflows
* autonomous tool execution
* persistent sessions
* intelligent context management
* on-device LLMs

The system is optimized around:

* a single lightweight local coding model
* deterministic execution
* structured tool usage
* high-quality retrieval
* compact context management

rather than:

* multi-agent orchestration
* cloud-scale inference
* massive distributed infrastructure

---

# 2. Core Architectural Philosophy

## Primary Principles

| Principle         | Description                      |
| ----------------- | -------------------------------- |
| Local-first       | optimized for local inference    |
| Lightweight       | minimal infrastructure           |
| Session-oriented  | persistent conversations         |
| Deterministic     | runtime handles execution safely |
| Structured        | schema-first outputs/tooling     |
| Observable        | deep tracing/debugging           |
| Retrieval-centric | retrieval over giant prompts     |
| Context-efficient | optimized for small models       |

---

# 3. System Hierarchy

```text id="akhld2"
Workspace
 ├── Sessions
 │     ├── Messages
 │     ├── Agent Runs
 │     ├── Compact Context
 │     └── Session Memory
 │
 ├── Workspace Memory
 ├── Retrieval Index
 ├── Tool Configuration
 ├── MCP Configuration
 └── Trace Logs
```

---

# 4. Top-Level Architecture

```text id="akhld3"
                    ┌─────────────────────┐
                    │   CLI / IDE Layer   │
                    └──────────┬──────────┘
                               │
                               ▼
                  ┌────────────────────────┐
                  │   Workspace Manager    │
                  └──────────┬─────────────┘
                             │
                             ▼
                  ┌────────────────────────┐
                  │    Session Manager     │
                  └──────────┬─────────────┘
                             │
                             ▼
                  ┌────────────────────────┐
                  │    Runtime Engine      │
                  │ Observe→Execute→Repair │
                  └──────────┬─────────────┘
                             │
      ┌──────────────────────┼──────────────────────┐
      │                      │                      │
      ▼                      ▼                      ▼
┌───────────────┐   ┌────────────────┐   ┌────────────────┐
│ Tool Runtime  │   │ Context Engine │   │ Memory System  │
└──────┬────────┘   └────────┬───────┘   └────────┬───────┘
       │                     │                    │
       ▼                     ▼                    ▼
┌───────────────┐   ┌────────────────┐   ┌────────────────┐
│ MCP Adapter   │   │ Retrieval Layer│   │ Persistence    │
└──────┬────────┘   └────────┬───────┘   └────────┬───────┘
       │                     │                    │
       └─────────────────────┼────────────────────┘
                             ▼
                  ┌────────────────────────┐
                  │ Local Inference Layer  │
                  │ Single Lightweight LLM │
                  └──────────┬─────────────┘
                             ▼
                  ┌────────────────────────┐
                  │ Ollama / llama.cpp     │
                  │ LM Studio / vLLM       │
                  └────────────────────────┘
```

---

# 5. Core Subsystems

# 5.1 Workspace Manager

Top-level persistent environment.

---

## Responsibilities

| Responsibility         | Description            |
| ---------------------- | ---------------------- |
| Workspace lifecycle    | create/open/export     |
| Shared retrieval index | repo intelligence      |
| Shared memory          | architecture knowledge |
| Shared configs         | model/tools/MCP        |
| Session isolation      | multiple conversations |

---

## Workspace Scope

Represents:

* one repository/project
* one AI runtime environment

---

# 5.2 Session Manager

Persistent conversation manager.

---

## Responsibilities

| Responsibility      | Description           |
| ------------------- | --------------------- |
| Session lifecycle   | create/resume/archive |
| Message persistence | chat history          |
| Context restoration | restore state         |
| Run tracking        | execution history     |
| Session compaction  | manage long sessions  |

---

# 5.3 Runtime Engine

Core execution orchestrator.

---

## Runtime Philosophy

Aksis uses:

```text id="akhld4"
short deterministic execution loops
```

instead of:

* recursive ReAct chains
* graph planners
* autonomous multi-agent orchestration

---

# Runtime Loop

```text id="akhld5"
Understand
→ Execute
→ Validate
→ Repair
```

---

## Responsibilities

| Responsibility      | Description      |
| ------------------- | ---------------- |
| Objective execution | run workflows    |
| Tool orchestration  | execute tools    |
| Validation          | verify outputs   |
| Repair loops        | iterative fixing |
| State persistence   | persist progress |

---

# 5.4 Local Inference Layer

Local-first model subsystem.

---

# Philosophy

Aksis is optimized for:

```text id="akhld6"
one lightweight local coding model
```

handling:

* planning
* tool calling
* summarization
* repair loops
* memory extraction

---

## Responsibilities

| Responsibility     | Description        |
| ------------------ | ------------------ |
| Local inference    | invoke local model |
| Streaming          | token streaming    |
| Structured outputs | JSON schemas       |
| Context handling   | compact prompts    |
| Retry handling     | malformed outputs  |

---

## Primary Targets

| Runtime          | Priority |
| ---------------- | -------- |
| Ollama Ollama    | P0       |
| llama.cpp server | P0       |
| LM Studio        | P1       |
| vLLM             | P1       |

---

## Provider Philosophy

Provider abstraction remains:

* modular
* extensible
* local-first

Cloud providers remain optional.

---

# 5.5 Context Engine

MOST IMPORTANT subsystem.

---

# Purpose

Small local models require:

```text id="akhld7"
high quality compact context
```

instead of giant prompts.

---

# Context Sources

```text id="akhld8"
Current Objective
      ↓
Active Run State
      ↓
Recent Messages
      ↓
Relevant Symbols
      ↓
Tool Outputs
      ↓
Session Memory
      ↓
Workspace Memory
      ↓
Compressed Summaries
```

---

## Responsibilities

| Responsibility   | Description       |
| ---------------- | ----------------- |
| Context assembly | prompt generation |
| Token budgeting  | compact prompts   |
| Compaction       | summarize history |
| Prioritization   | rank relevance    |
| Context cleanup  | remove noise      |

---

# 5.6 Retrieval Layer

PRIMARY intelligence subsystem.

---

# Philosophy

For local coding agents:

```text id="akhld9"
retrieval quality matters more than giant prompts
```

---

# Retrieval Priority

```text id="akhld10"
1. Symbol lookup
2. Import traversal
3. Nearby code
4. Filename heuristics
5. Git relevance
6. Embeddings
```

---

# Technologies

| Purpose  | Technology  |
| -------- | ----------- |
| Parsing  | tree-sitter |
| Search   | ripgrep     |
| Watching | watchfiles  |

---

# Embedding Philosophy

Embeddings are:

```text id="akhld11"
augmentation
NOT primary retrieval
```

---

## Embedding Usage

Used for:

* workspace memory
* semantic recall
* architectural search

NOT:

* primary code retrieval

---

# 5.7 Tool Runtime

Structured deterministic execution.

---

# Philosophy

```text id="akhld12"
model decides intent
runtime executes safely
```

---

## Responsibilities

| Responsibility       | Description        |
| -------------------- | ------------------ |
| Tool registration    | manage tools       |
| Validation           | schema validation  |
| Safe execution       | runtime control    |
| Permissions          | restrict access    |
| Result normalization | structured outputs |

---

## Native Tools

| Tool          | Priority |
| ------------- | -------- |
| read_file     | P0       |
| write_file    | P0       |
| grep          | P0       |
| terminal      | P0       |
| git_status    | P0       |
| git_diff      | P0       |
| apply_patch   | P1       |
| symbol_lookup | P1       |

---

# 5.8 MCP Integration Layer

External tool interoperability.

---

## Responsibilities

| Responsibility         | Description      |
| ---------------------- | ---------------- |
| MCP discovery          | discover servers |
| Tool adaptation        | normalize tools  |
| Permission enforcement | security         |
| Transport management   | stdio/HTTP       |

---

## Architecture

```text id="akhld13"
MCP Server
    ↓
MCP Adapter
    ↓
Internal Tool Interface
```

---

# 5.9 Memory System

Compact high-value memory.

---

# Philosophy

Small models require:

```text id="akhld14"
minimal high-signal memory
```

instead of giant conversation history.

---

# Memory Hierarchy

```text id="akhld15"
Workspace Memory
      ↓
Session Memory
      ↓
Run Memory
```

---

## Memory Examples

### Good

```text id="akhld16"
Auth system uses JWT middleware in auth/middleware.py
```

---

### Bad

```text id="akhld17"
Earlier conversation discussed multiple authentication ideas...
```

---

# 5.10 Observability System

CRITICAL subsystem.

---

# Philosophy

```text id="akhld18"
agent systems without tracing are impossible to debug
```

---

# Trace Hierarchy

```text id="akhld19"
Workspace
  → Session
      → Run
          → Step
              → LLM Call
              → Tool Call
              → Retrieval
              → Compaction
```

---

## Responsibilities

| Responsibility      | Description            |
| ------------------- | ---------------------- |
| Structured tracing  | event recording        |
| Replay support      | execution replay       |
| Debugging           | runtime analysis       |
| Metrics             | token/latency tracking |
| Session diagnostics | debugging workflows    |

---

# Trace Storage

## MVP

```text id="akhld20"
JSONL structured traces
```

---

## Future

* OpenTelemetry
* Langfuse/OpenInference

---

# 5.11 Persistence Layer

Lightweight local persistence.

---

# Storage Strategy

| Data       | Storage                |
| ---------- | ---------------------- |
| Metadata   | SQLite                 |
| Traces     | JSONL                  |
| Assets     | filesystem             |
| Embeddings | SQLite/numpy initially |

---

# Philosophy

Avoid:

* Postgres
* Redis
* distributed infra

---

# 6. Execution Flow

```text id="akhld21"
User Objective
      ↓
Workspace Resolution
      ↓
Session Resolution
      ↓
Context Assembly
      ↓
Local LLM Invocation
      ↓
Structured Tool Calls
      ↓
Tool Execution
      ↓
Validation
      ↓
Repair Loop
      ↓
Persistence
      ↓
Context Compaction
      ↓
Complete
```

---

# 7. Structured Output Philosophy

CRITICAL for local models.

---

# Principle

Aksis uses:

```text id="akhld22"
schema-constrained outputs
```

instead of:

```text id="akhld23"
freeform ReAct parsing
```

---

# Benefits

| Benefit             | Reason                |
| ------------------- | --------------------- |
| Lower hallucination | strict schemas        |
| Better retries      | deterministic parsing |
| Easier debugging    | structured traces     |
| Stable execution    | predictable runtime   |

---

# 8. Context Compaction Strategy

Long sessions require aggressive compaction.

---

# Compaction Pipeline

```text id="akhld24"
Raw History
    ↓
Decision Extraction
    ↓
Summary Compression
    ↓
Memory Persistence
    ↓
History Trimming
```

---

# Preserve

* constraints
* TODOs
* failures
* architectural decisions

---

# Discard

* verbose reasoning
* repetitive logs
* low-value outputs

---

# 9. Security Model

---

# Execution Isolation

Commands execute in:

* isolated subprocesses
* workspace-scoped directories

---

# Restrictions

| Restriction         | Purpose              |
| ------------------- | -------------------- |
| Timeouts            | prevent hangs        |
| Tool permissions    | safety               |
| Directory isolation | workspace security   |
| MCP allowlists      | external tool safety |

---

# 10. Export / Import

Built into architecture from beginning.

---

# Exportable Units

## Workspace Export

Contains:

* sessions
* traces
* configs
* memories

---

## Session Export

Contains:

* messages
* runs
* summaries
* tool history

---

# Format

```text id="akhld25"
.akx
```

internally:

```text id="akhld26"
tar.gz + JSON metadata
```

---

# 11. CLI Philosophy

Workspace-first UX.

---

# Example Commands

```bash id="akhld27"
aksis workspace open .

aksis session new "Fix failing tests"

aksis run
```

---

# Additional Commands

```bash id="akhld28"
aksis trace view
aksis session resume
aksis export workspace
```

---

# 12. MVP Scope

## Included

* workspace persistence
* sessions
* local inference
* structured tool calls
* filesystem/terminal tools
* symbol-aware retrieval
* context compaction
* tracing
* MCP support

---

## Deferred

* multi-agent systems
* distributed execution
* cloud orchestration
* collaborative workspaces
* heavy vector infra

---

# 13. Final Architectural Identity

Aksis is:

```text id="akhld29"
a lightweight local-first execution-oriented AI runtime
```

optimized for:

* persistent coding workflows
* on-device LLMs
* deterministic execution
* compact context management
* structured tooling
* observable agent loops.
