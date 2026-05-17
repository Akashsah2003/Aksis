Below is a **drop-in design document** for what you’re missing: a proper **Working Memory System (SessionState + Summary + Window + Updates)** that fits cleanly into your current Aksis runtime.

This is designed to integrate directly with your existing:

* RuntimeEngine
* SessionManager
* Memory system (Phase 7)
* Retrieval + compaction pipeline

---

# 📄 Aksis Working Memory System (WMS) Design

## 1. Purpose

The Working Memory System (WMS) fixes a core issue in Aksis:

> The agent loses task continuity across multi-step reasoning and tool execution.

It introduces a **structured, persistent-in-session cognition layer** that sits between raw chat history and long-term memory.

---

# 2. Core Idea

Instead of relying only on:

* ❌ raw chat history
* ❌ long-term memory (facts only)

We introduce:

```text
✔ Session Working Memory (SWM)
```

Which stores:

* task state
* progress
* decisions
* pending steps
* current focus

---

# 3. High-Level Architecture

```text
User Input
   ↓
RuntimeEngine
   ↓
┌──────────────────────────────┐
│ Working Memory System (WMS)   │
├──────────────────────────────┤
│ 1. SessionState (structured)  │
│ 2. SessionSummary (compressed)│
│ 3. Message Window (raw chat)  │
│ 4. Memory Retrieval (facts)   │
└──────────────────────────────┘
   ↓
LLM Prompt Builder
   ↓
Model Execution
```

---

# 4. Core Components

---

# 4.1 SessionState (CRITICAL COMPONENT)

This is the **source of truth for ongoing tasks**.

### Schema

```python
class SessionState:
    session_id: str

    goal: str                     # current user objective
    status: str                   # active | blocked | completed

    completed_steps: list[str]    # executed steps
    pending_steps: list[str]      # remaining steps

    current_step: str             # what agent is doing now

    working_context: dict         # dynamic working variables

    last_action: str              # last tool/action taken
    last_result: str              # last tool output summary

    failures: list[str]           # errors encountered

    updated_at: datetime
```

---

## Why this matters

This replaces fragile “chat memory” with:

> a deterministic execution state machine

---

# 4.2 Session Summary (Compressed Narrative)

This is a **human-readable compressed state**.

### Schema

```python
class SessionSummary:
    session_id: str
    summary_text: str
    key_decisions: list[str]
    last_updated: datetime
```

---

## Example

```text
User is fixing JWT authentication bug.
We identified missing expiry validation in auth.py.
Patch applied but tests not run yet.
Next step: execute test suite.
```

---

## Purpose

* reduces token usage
* preserves long context
* stabilizes multi-step reasoning

---

# 4.3 Message Window (Short-term Context)

This is your existing fix:

```text
last N messages (5–15 exchanges)
```

But now it becomes a **bounded UI layer**, not the main memory.

---

## Rule

```text
Window ≠ Memory
Window = Recency buffer only
```

---

# 4.4 Memory Layer (existing Phase 7)

Your current system:

* semantic memory
* procedural memory

This remains unchanged.

But now it is used as:

> long-term knowledge injection only

---

# 5. Context Assembly Pipeline (IMPORTANT)

This is how prompt is built:

```text
Step 1: Load SessionState
Step 2: Load SessionSummary
Step 3: Load last N messages
Step 4: Retrieve relevant memories
Step 5: Retrieve code context (RAG)
Step 6: Build final prompt
```

---

## Final Prompt Structure

```text
[SYSTEM]

[SESSION SUMMARY]
...

[SESSION STATE]
Goal:
Completed:
Pending:
Current Step:

[RECENT CHAT WINDOW]
User: ...
Assistant: ...

[RETRIEVED MEMORY]
...

[CODE CONTEXT]
...

[USER QUERY]
...
```

---

# 6. SessionState Update Loop (CRITICAL)

After EVERY model response:

```text
LLM Output → Parsed → State Updater → Persist
```

---

## Update rules

### After tool execution:

```python
state.completed_steps.append(step)
state.last_action = tool_name
state.last_result = tool_output_summary
```

---

### After planning:

```python
state.pending_steps = updated_plan
state.current_step = next_step
```

---

### On failure:

```python
state.failures.append(error)
state.status = "blocked"
```

---

# 7. Session Summary Updater

This runs periodically OR after major milestones.

---

## Trigger conditions

* every 3–5 steps
* tool failure
* plan completion
* compaction event

---

## Algorithm

```text
Input:
- SessionState
- last N messages

Output:
- condensed summary
- key decisions list
```

---

## Example update

Before:

> long chat history

After:

```text
Fixed JWT expiry validation bug in auth.py.
Applied patch via apply_patch tool.
Test execution pending.
```

---

# 8. How this fixes your original problem

Your issue was:

> “Agent forgot step 1 when doing step 2”

Now:

### Step 1 stored in:

* SessionState.completed_steps

### Step 2 aware via:

* SessionSummary

### Immediate continuity via:

* Message window

So even if chat window shifts:

```text
✔ state persists
✔ summary persists
✔ window supports recency
```

---

# 9. Integration with your current LLD

You only need to add:

## New module:

```text
SessionWorkingMemoryManager
```

---

## Responsibilities:

* load state
* update state
* build prompt context
* trigger summary updates

---

## Hooks into:

* RuntimeEngine
* Planner
* Executor
* Memory system (Phase 7)

---

# 10. Minimal DB Extension (SQLite)

```sql
CREATE TABLE session_state (
    session_id TEXT PRIMARY KEY,
    goal TEXT,
    status TEXT,
    state_json TEXT,
    updated_at TIMESTAMP
);

CREATE TABLE session_summary (
    session_id TEXT PRIMARY KEY,
    summary TEXT,
    key_decisions TEXT,
    updated_at TIMESTAMP
);
```

---

# 11. Key Design Principle

> Session history is passive
> SessionState is active control system

---

# 12. Final System Mental Model

Aksis memory becomes:

```text
LONG TERM MEMORY (facts)
        ↑
SESSION MEMORY (working state + summary)
        ↑
RECENT WINDOW (chat)
```

---

# 13. One-line definition

```text
Aksis Working Memory System is a structured session-level execution state machine that maintains task continuity using SessionState, compressed summaries, and bounded chat history to ensure multi-step agent reliability.
```

---

# 14. What this unlocks for you

Once implemented, you get:

* stable multi-step agents
* no “forgot step” issues
* reliable tool chains
* debug-friendly execution
* predictable planning loops

---

If you want next step, I can design:

* **Planner → Executor → State machine loop diagram**
* or **automatic “plan repair” system (very powerful for coding agents)**
