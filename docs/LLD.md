# Aksis — Low Level Design (LLD v2)

## Lightweight Local-First AI Runtime

---

# 1. Repository Structure

```text id="lld1"
aksis/
│
├── apps/
│   ├── cli/
│   │   ├── main.py
│   │   ├── commands/
│   │   └── tui/
│   │
│   └── daemon/
│
├── aksis/
│   ├── runtime/
│   ├── providers/
│   ├── context/
│   ├── retrieval/
│   ├── indexing/
│   ├── tools/
│   ├── mcp/
│   ├── memory/
│   ├── tracing/
│   ├── storage/
│   ├── workspace/
│   ├── sessions/
│   ├── exports/
│   ├── config/
│   ├── events/
│   └── shared/
│
├── tests/
├── scripts/
├── docs/
│
├── pyproject.toml
├── uv.lock
└── README.md
```

---

# 2. Core Runtime Hierarchy

```text id="lld2"
Workspace
 └── Session
      └── AgentRun
           └── RunStep
```

---

# 3. Core Domain Models

# 3.1 Workspace

Represents:

* repository root
* shared runtime environment

---

## Model

```python id="lld3"
class Workspace:
    id: UUID

    name: str

    root_path: str

    created_at: datetime
    updated_at: datetime

    config: WorkspaceConfig
```

---

## Responsibilities

| Responsibility    | Description        |
| ----------------- | ------------------ |
| Repo management   | project root       |
| Shared retrieval  | repo intelligence  |
| Shared memory     | architecture facts |
| Shared configs    | providers/tools    |
| Session container | multiple chats     |

---

# 3.2 Session

Persistent AI interaction boundary.

---

## Model

```python id="lld4"
class Session:
    id: UUID

    workspace_id: UUID

    title: str

    status: SessionStatus

    created_at: datetime
    updated_at: datetime

    compact_summary: str | None
```

---

# Session Status

```python id="lld5"
class SessionStatus(Enum):
    ACTIVE
    ARCHIVED
    COMPLETED
```

---

# 3.3 Message

Canonical provider-independent message schema.

---

## Model

```python id="lld6"
class Message:
    id: UUID

    session_id: UUID

    role: Role

    parts: list[ContentPart]

    metadata: dict

    created_at: datetime
```

---

# Roles

```python id="lld7"
class Role(Enum):
    SYSTEM
    USER
    ASSISTANT
    TOOL
```

---

# 3.4 Content Parts

Future-proof structured content.

---

## Base Type

```python id="lld8"
class ContentPart(ABC):
    type: str
```

---

## Variants

```python id="lld9"
TextPart
ReasoningPart
ToolCallPart
ToolResultPart
FileReferencePart
DiffPart
```

---

# 3.5 AgentRun

One execution cycle.

---

## Model

```python id="lld10"
class AgentRun:
    id: UUID

    session_id: UUID

    objective: str

    status: RunStatus

    started_at: datetime

    completed_at: datetime | None
```

---

# Run Status

```python id="lld11"
class RunStatus(Enum):
    RUNNING
    FAILED
    COMPLETED
    CANCELLED
```

---

# 3.6 RunStep

Smallest execution unit.

---

## Model

```python id="lld12"
class RunStep:
    id: UUID

    run_id: UUID

    reasoning: str

    action: PlannedAction | None

    observation: Observation | None

    status: StepStatus
```

---

# 4. Runtime Engine

CORE orchestrator.

---

# Architecture

```text id="lld13"
RuntimeEngine
 ├── ContextBuilder
 ├── Planner
 ├── Executor
 ├── Validator
 ├── RepairEngine
 └── CompactionCoordinator
```

---

# 4.1 RuntimeEngine

---

## Interface

```python id="lld14"
class RuntimeEngine:

    async def execute(
        self,
        session_id: UUID,
        objective: str
    ) -> AgentRun
```

---

# Runtime Flow

```text id="lld15"
build context
    ↓
invoke model
    ↓
validate response
    ↓
execute tool
    ↓
collect observation
    ↓
repair if needed
    ↓
persist state
    ↓
compact context
```

---

# 4.2 Planner

Small deterministic planner.

---

## Responsibilities

| Responsibility      | Description        |
| ------------------- | ------------------ |
| Parse model outputs | structured outputs |
| Decide next step    | tool/final         |
| Track completion    | loop termination   |

---

## Output Model

```python id="lld16"
class PlannedAction:
    type: ActionType

    tool_name: str | None

    args: dict | None

    final_response: str | None
```

---

# 4.3 Validator

CRITICAL for local models.

---

## Responsibilities

| Responsibility      | Description        |
| ------------------- | ------------------ |
| JSON validation     | schema parsing     |
| Tool validation     | valid tool names   |
| Argument validation | schema enforcement |
| Retry triggers      | malformed outputs  |

---

# Validation Strategy

```text id="lld17"
model output
    ↓
json parser
    ↓
schema validation
    ↓
retry/repair if invalid
```

---

# 4.4 Repair Engine

Handles:

* malformed JSON
* failed tools
* invalid edits
* hallucinated tools

---

## Philosophy

```text id="lld18"
runtime repairs model instability
```

instead of trusting the model blindly.

---

# 5. Local Inference Layer

---

# Architecture

```text id="lld19"
InferenceManager
 ├── ProviderRegistry
 ├── PromptFormatter
 ├── StructuredOutputHandler
 └── StreamHandler
```

---

# 5.1 Provider Interface

```python id="lld20"
class ProviderAdapter(ABC):

    async def generate(
        self,
        request: ChatRequest
    ) -> ChatResponse

    async def stream_generate(
        self,
        request: ChatRequest
    ) -> AsyncIterator[StreamChunk]
```

---

# 5.2 ChatRequest

```python id="lld21"
class ChatRequest:
    model: str

    messages: list[Message]

    tools: list[ToolSchema]

    response_schema: dict | None

    temperature: float
```

---

# 5.3 Primary Provider Targets

| Runtime       | Priority |
| ------------- | -------- |
| Ollama Ollama | P0       |
| llama.cpp     | P0       |
| LM Studio     | P1       |

---

# 5.4 Structured Output Handling

MANDATORY for small local models.

---

# Output Strategy

```text id="lld22"
LLM Output
    ↓
JSON extraction
    ↓
Schema validation
    ↓
Repair if invalid
```

---

# 6. Context Engine

MOST IMPORTANT subsystem.

---

# Architecture

```text id="lld23"
ContextEngine
 ├── ContextBuilder
 ├── BudgetManager
 ├── RetrievalCoordinator
 ├── SummaryManager
 └── Compactor
```

---

# 6.1 Context Layers

```text id="lld24"
P0 Current Objective
P1 Active Step State
P2 Recent Messages
P3 Relevant Symbols
P4 Tool Results
P5 Session Memory
P6 Workspace Memory
P7 Compact Summary
```

---

# 6.2 Context Builder

---

## Responsibilities

| Responsibility     | Description       |
| ------------------ | ----------------- |
| Assemble prompts   | compact prompts   |
| Prioritize context | relevance ranking |
| Enforce budgets    | token limits      |
| Remove noise       | context cleanup   |

---

# 6.3 Budget Strategy

Small models require:

```text id="lld25"
strict token budgeting
```

---

# Suggested Allocation

| Context Type    | Allocation |
| --------------- | ---------- |
| Retrieved Code  | 40%        |
| Recent Messages | 25%        |
| Tool Results    | 15%        |
| Memory          | 10%        |
| Output Reserve  | 10%        |

---

# 6.4 Compaction

---

# Preserve

* decisions
* TODOs
* failures
* constraints

---

# Remove

* verbose reasoning
* repetitive outputs
* large logs

---

# 7. Retrieval Layer

PRIMARY intelligence subsystem.

---

# Architecture

```text id="lld26"
RetrievalEngine
 ├── SymbolIndexer
 ├── FileIndexer
 ├── DependencyGraph
 ├── SearchEngine
 └── EmbeddingStore
```

---

# 7.1 Retrieval Priority

```text id="lld27"
1. Symbol lookup
2. Import traversal
3. Nearby definitions
4. Filename relevance
5. Git diff relevance
6. Embedding expansion
```

---

# 7.2 Symbol Indexer

Uses:

* tree-sitter
* AST traversal
* symbol extraction

---

## Indexed Data

```python id="lld28"
class Symbol:
    name: str

    type: str

    file_path: str

    start_line: int
    end_line: int
```

---

# 7.3 Embeddings

Embeddings are:

```text id="lld29"
secondary retrieval augmentation
```

---

# Usage

Used for:

* architectural search
* memory retrieval
* fuzzy search

---

# Initial Strategy

```text id="lld30"
SQLite + numpy vectors
```

instead of heavy vector DB infra.

---

# 8. Tool Runtime

---

# Architecture

```text id="lld31"
ToolRuntime
 ├── ToolRegistry
 ├── Executor
 ├── PermissionManager
 ├── Sandbox
 └── ResultNormalizer
```

---

# 8.1 Tool Interface

```python id="lld32"
class Tool(ABC):
    name: str

    description: str

    input_schema: dict

    async def execute(
        self,
        ctx,
        args
    ) -> ToolResult
```

---

# 8.2 ToolResult

```python id="lld33"
class ToolResult:
    success: bool

    content: str

    metadata: dict

    duration_ms: int
```

---

# 8.3 Recommended Native Tools

| Tool          | Purpose           |
| ------------- | ----------------- |
| read_file     | file access       |
| write_file    | file editing      |
| grep          | fast search       |
| terminal      | command execution |
| git_diff      | repo awareness    |
| git_status    | repo state        |
| apply_patch   | safe editing      |
| symbol_lookup | AST retrieval     |

---

# 9. MCP Integration

---

# Architecture

```text id="lld34"
MCPManager
 ├── MCPRegistry
 ├── MCPTransport
 ├── MCPToolAdapter
 └── PermissionLayer
```

---

# Flow

```text id="lld35"
MCP Server
    ↓
MCP Adapter
    ↓
Internal Tool Interface
```

---

# Why?

Provides:

* unified tracing
* unified validation
* permissions
* deterministic execution

---

# 10. Memory System

---

# Architecture

```text id="lld36"
MemoryManager
 ├── WorkspaceMemory
 ├── SessionMemory
 ├── MemoryExtractor
 └── MemoryRetriever
```

---

# Memory Philosophy

```text id="lld37"
small high-value memories only
```

---

# Examples

Good:

```text id="lld38"
Payments use Stripe webhook retries.
```

Bad:

```text id="lld39"
Long conversation about payments and retry discussions...
```

---

# 11. Tracing System

CRITICAL subsystem.

---

# Architecture

```text id="lld40"
TracingSystem
 ├── EventBus
 ├── SpanManager
 ├── TraceWriter
 ├── ReplayEngine
 └── MetricsCollector
```

---

# 11.1 Trace Hierarchy

```text id="lld41"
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

# 11.2 Trace Event

```python id="lld42"
class TraceEvent:
    trace_id: UUID

    span_id: UUID

    parent_span_id: UUID | None

    event_type: str

    timestamp: datetime

    metadata: dict
```

---

# 11.3 Trace Storage

## MVP

```text id="lld43"
JSONL structured traces
```

---

# Example

```json id="lld44"
{
  "event": "tool.execute",
  "tool": "read_file",
  "duration_ms": 14,
  "session_id": "...",
  "run_id": "..."
}
```

---

# 12. Persistence Layer

---

# Storage Strategy

| Data       | Storage      |
| ---------- | ------------ |
| Metadata   | SQLite       |
| Traces     | JSONL        |
| Assets     | filesystem   |
| Embeddings | SQLite/numpy |

---

# 12.1 SQLite Schema

---

# Workspaces

```sql id="lld45"
CREATE TABLE workspaces (
    id TEXT PRIMARY KEY,
    name TEXT,
    root_path TEXT,
    created_at TIMESTAMP
);
```

---

# Sessions

```sql id="lld46"
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    workspace_id TEXT,
    title TEXT,
    status TEXT,
    compact_summary TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

---

# Messages

```sql id="lld47"
CREATE TABLE messages (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    role TEXT,
    content_json TEXT,
    metadata_json TEXT,
    created_at TIMESTAMP
);
```

---

# Runs

```sql id="lld48"
CREATE TABLE runs (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    objective TEXT,
    status TEXT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);
```

---

# Run Steps

```sql id="lld49"
CREATE TABLE run_steps (
    id TEXT PRIMARY KEY,
    run_id TEXT,
    reasoning TEXT,
    action_json TEXT,
    observation_json TEXT,
    status TEXT
);
```

---

# Memories

```sql id="lld50"
CREATE TABLE memories (
    id TEXT PRIMARY KEY,
    workspace_id TEXT,
    session_id TEXT,
    memory_type TEXT,
    content TEXT
);
```

---

# 13. Event System

Internal event-driven coordination.

---

# Event Examples

```text id="lld51"
tool.executed
memory.persisted
context.compacted
run.completed
```

---

# Benefits

* loose coupling
* replay support
* extensibility
* debugging

---

# 14. Export / Import

---

# Export Format

```text id="lld52"
.akx
```

---

# Structure

```text id="lld53"
workspace.akx
 ├── metadata.json
 ├── sessions/
 ├── memories/
 ├── traces/
 ├── configs/
 └── assets/
```

---

# 15. Recommended MVP Stack

| Layer         | Technology        |
| ------------- | ----------------- |
| Runtime       | Python asyncio    |
| Local LLM     | Ollama Ollama     |
| Parsing       | tree-sitter       |
| Search        | ripgrep           |
| DB            | SQLite            |
| CLI           | Typer + Rich      |
| Serialization | msgspec           |
| Config        | pydantic-settings |
| HTTP          | httpx             |
| Logging       | structlog         |

---

# 16. MVP Build Order

---

# Phase 1

Workspace/session persistence

---

# Phase 2

Local inference layer

* Ollama adapter
* structured outputs

---

# Phase 3

Runtime loop

---

# Phase 4

Filesystem + terminal tools

---

# Phase 5

Symbol-aware retrieval

---

# Phase 6

Context compaction

---

# Phase 7

Memory system

---

# Phase 8

Tracing

---

# Phase 9

MCP support

---

# 17. Final Architecture Identity

Aksis is:

```text id="lld54"
a lightweight deterministic execution-oriented AI runtime
```

optimized for:

* single local coding models
* compact context engineering
* structured tool execution
* persistent coding workflows
* observable agent execution
* efficient local inference.
