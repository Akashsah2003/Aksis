# Aksis — Foundational Engineering Decisions (FED v1)

## Project Identity

Aksis is:

```text
a lightweight local-first coding runtime
```

optimized for:

* on-device LLMs
* deterministic execution
* persistent coding workflows
* structured tool usage
* efficient context management
* observable agent execution

Aksis is NOT:

* a multi-agent platform
* a cloud orchestration framework
* a distributed AI runtime
* an autonomous general-purpose AI system

---

# 1. Core Engineering Principles

## P1 — Local-First

Architecture must optimize for:

* local inference
* low RAM usage
* minimal background infrastructure
* consumer hardware

Cloud providers remain optional.

---

## P2 — Deterministic Over Autonomous

Runtime handles:

* execution
* validation
* repair
* permissions
* persistence

The model handles:

* intent
* planning
* reasoning

---

## P3 — Structured Over Freeform

All critical runtime interactions must use:

* strict JSON schemas
* validated outputs
* deterministic parsing

Avoid:

* freeform ReAct parsing
* unconstrained generations

---

## P4 — Retrieval Over Giant Context

Primary intelligence source:

* symbol-aware retrieval
* file relationships
* exact code lookup

NOT:

* giant prompts
* excessive history
* naive vector-RAG

---

## P5 — Observability Over Hidden Magic

All runtime actions must be:

* traceable
* replayable
* inspectable

Tracing is a first-class subsystem.

---

## P6 — Simplicity Over Orchestration

Avoid:

* multi-agent systems
* graph orchestration
* distributed execution
* microservices

Prefer:

* single runtime loop
* simple async architecture
* lightweight persistence

---

## P7 — Execution Quality Over Agent Complexity

Aksis should optimize:

* reliable tool execution
* accurate retrieval
* stable edits
* compact context

instead of:

* elaborate reasoning chains
* recursive planning
* autonomous agent swarms

---

# 2. MVP Scope Decisions

## Included in MVP

| Feature                | Decision |
| ---------------------- | -------- |
| Workspace management   | YES      |
| Persistent sessions    | YES      |
| Ollama/local inference | YES      |
| Structured tool calls  | YES      |
| File tools             | YES      |
| Terminal tool          | YES      |
| Runtime loop           | YES      |
| Symbol-aware retrieval | YES      |
| Context compaction     | YES      |
| Structured tracing     | YES      |
| Import/export          | YES      |

---

## Excluded from MVP

| Feature                      | Decision |
| ---------------------------- | -------- |
| Multi-agent orchestration    | NO       |
| GUI/Desktop app              | NO       |
| Distributed execution        | NO       |
| Heavy vector infrastructure  | NO       |
| Cloud-first architecture     | NO       |
| Collaborative sessions       | NO       |
| Autonomous background agents | NO       |

---

# 3. Runtime Contract

## Runtime Philosophy

Runtime loops must remain:

```text
short
deterministic
observable
recoverable
```

---

# Runtime Loop

```text
Understand
→ Execute
→ Validate
→ Repair
```

---

# Runtime Decisions

| Decision                     | Value                 |
| ---------------------------- | --------------------- |
| Tool execution               | synchronous initially |
| Parallel tools               | NO initially          |
| Multiple tool calls per step | NO initially          |
| Replay support               | YES                   |
| Run persistence              | YES                   |
| Crash recovery               | YES                   |
| Step limits                  | REQUIRED              |
| Retry limits                 | REQUIRED              |

---

# Runtime Safety Limits

| Protection    | Decision |
| ------------- | -------- |
| max_steps     | enforced |
| max_retries   | enforced |
| tool_timeouts | enforced |
| token_budgets | enforced |

---

# 4. Local Inference Decisions

## Primary Runtime Targets

| Runtime          | Priority |
| ---------------- | -------- |
| Ollama           | P0       |
| llama.cpp server | P0       |
| LM Studio        | P1       |

---

# Model Constraints

Target environment:

```text
single lightweight local coding model
8B–14B quantized
consumer laptop hardware
<=16GB RAM preferred
```

---

# Provider Philosophy

Provider abstraction remains:

* modular
* local-first
* OpenAI-compatible internally

Cloud providers remain optional.

---

# 5. Structured Output Contract

## All runtime actions use structured schemas.

---

# Action Schema

```json
{
  "type": "tool_call",
  "tool": "read_file",
  "args": {}
}
```

---

# Final Response Schema

```json
{
  "type": "final",
  "message": "..."
}
```

---

# Repair Schema

```json
{
  "error": "...",
  "recovery_action": "..."
}
```

---

# Validation Rules

Runtime must:

* validate JSON
* validate schemas
* validate tool names
* validate arguments

before execution.

---

# 6. Tool Runtime Decisions

## Tool Philosophy

```text
model decides intent
runtime executes safely
```

---

# Initial Native Tools

| Tool          | Decision |
| ------------- | -------- |
| read_file     | YES      |
| write_file    | YES      |
| grep          | YES      |
| terminal      | YES      |
| git_status    | YES      |
| git_diff      | YES      |
| apply_patch   | YES      |
| symbol_lookup | YES      |

---

# Editing Strategy

Decision:

```text
diff/symbol-based editing
```

Avoid:

* full-file rewrites
* raw freeform edits

---

# Security Decisions

| Decision               | Value            |
| ---------------------- | ---------------- |
| Workspace isolation    | REQUIRED         |
| Sandboxed execution    | REQUIRED         |
| Arbitrary shell access | controlled       |
| File writes            | workspace-scoped |
| Tool permissions       | enforced         |

---

# 7. Retrieval Decisions

## Retrieval Philosophy

```text
symbol-aware retrieval first
embeddings second
```

---

# Retrieval Priority

```text
1. Symbol lookup
2. Import traversal
3. Nearby definitions
4. Filename heuristics
5. Git relevance
6. Embedding expansion
```

---

# Retrieval Decisions

| Decision             | Value                 |
| -------------------- | --------------------- |
| Primary retrieval    | AST/symbol-based      |
| Chunking             | symbol/function-based |
| Fixed token chunking | avoid                 |
| Embeddings           | augmentation only     |

---

# Initial Retrieval Stack

| Purpose  | Technology  |
| -------- | ----------- |
| Parsing  | tree-sitter |
| Search   | ripgrep     |
| Watching | watchfiles  |

---

# Embedding Decisions

Embeddings used for:

* workspace memory
* semantic search
* architectural recall

NOT:

* primary code retrieval

---

# Initial Embedding Strategy

```text
SQLite + local embeddings
```

No heavy vector DB initially.

---

# 8. Context Management Decisions

## Context Philosophy

```text
compact high-signal context only
```

---

# Context Layers

```text
Current Objective
→ Active Step State
→ Recent Messages
→ Relevant Symbols
→ Tool Results
→ Session Memory
→ Workspace Memory
→ Compact Summary
```

---

# Context Rules

## Preserve

* decisions
* TODOs
* failures
* constraints

---

## Discard

* verbose reasoning
* repetitive logs
* excessive history

---

# Session Window

Decision:

```text
last 4–8 interactions prioritized
```

Older history:

* summarized
* compacted
* memory extracted

---

# 9. Memory Decisions

## Memory Philosophy

```text
small high-value memory only
```

---

# Store ONLY

* architecture facts
* coding conventions
* unresolved issues
* debugging discoveries

---

# Avoid

* verbose summaries
* conversational history
* noisy observations

---

# 10. Observability Decisions

## Tracing Philosophy

```text
all runtime actions must be observable
```

---

# Trace Hierarchy

```text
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

# Initial Trace Storage

```text
structured JSONL traces
```

---

# Trace Requirements

Tracing must include:

* replay support
* token tracking
* latency tracking
* retrieval diagnostics
* tool diagnostics

---

# Standard Trace Fields

| Field       | Required |
| ----------- | -------- |
| trace_id    | YES      |
| session_id  | YES      |
| run_id      | YES      |
| span_type   | YES      |
| latency_ms  | YES      |
| token_count | YES      |

---

# 11. Persistence Decisions

## Storage Philosophy

```text
lightweight local persistence
```

---

# Storage Strategy

| Data       | Storage      |
| ---------- | ------------ |
| Metadata   | SQLite       |
| Traces     | JSONL        |
| Assets     | filesystem   |
| Embeddings | SQLite/numpy |

---

# Session Semantics

Decision:

```text
append-only immutable history
```

with:

* summaries
* replay support
* export/import

---

# 12. Prompt Architecture Decisions

## Prompt Philosophy

Prompts are:

```text
versioned modular runtime components
```

---

# Prompt Types

| Prompt         | Purpose           |
| -------------- | ----------------- |
| System Prompt  | runtime rules     |
| Task Prompt    | current objective |
| Context Prompt | retrieved state   |
| Tool Prompt    | schemas/examples  |
| Repair Prompt  | recovery          |

---

# Prompt Rules

Prompts must:

* remain modular
* remain testable
* avoid excessive verbosity
* optimize for local models

---

# 13. CLI Decisions

## UX Philosophy

```text
workspace-first CLI
```

---

# Initial Interface

CLI-first.

No GUI/TUI initially.

---

# Example Commands

```bash
aksis workspace open .

aksis session new "Fix failing tests"

aksis run
```

---

# 14. Testing Strategy

## Required Test Types

| Test Type               | Required |
| ----------------------- | -------- |
| Unit tests              | YES      |
| Golden tests            | YES      |
| Replay tests            | YES      |
| Runtime loop tests      | YES      |
| Schema validation tests | YES      |

---

# Golden Tests

Critical for:

* structured outputs
* local model stability
* repair behavior

---

# 15. Final Architectural Identity

Aksis is:

```text
a lightweight deterministic local AI execution runtime
```

focused on:

* local coding models
* reliable execution
* structured tooling
* compact context engineering
* persistent coding workflows
* observable runtime behavior.
