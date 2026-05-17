import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone
from aksis.memory.engine import MemoryManager
from aksis.memory.models import Memory, MemoryType
from aksis.runtime.models import AgentRun, RunStep, StepStatus, RunStatus, PlannedAction
from aksis.inference.models import ChatResponse
from aksis.inference.manager import InferenceResult

def test_format_run_history():
    storage = MagicMock()
    inference = MagicMock()
    engine = MemoryManager(storage, inference, "m", "p")
    
    run = AgentRun(session_id="s1", objective="test obj")
    steps = [
        RunStep(run_id=run.id, reasoning="r1", action=PlannedAction(type="tool_call", tool_name="t1"), observation={"ok":True}, status=StepStatus.COMPLETED)
    ]
    
    history = engine._format_run_history(run, steps)
    assert "Objective: test obj" in history
    assert "Reasoning: r1" in history
    assert "Action: call t1" in history

def test_parse_facts():
    engine = MemoryManager(MagicMock(), MagicMock(), "m", "p")
    text = "- Fact 1\n* Fact 2\n1. Fact 3\nPlain fact"
    facts = engine._parse_facts(text)
    assert facts == ["Fact 1", "Fact 2", "Fact 3", "Plain fact"]

def test_extract_and_store():
    storage = MagicMock()
    inference = AsyncMock()
    
    mock_response = ChatResponse(message="- Fact A\n- Fact B")
    inference.generate.return_value = InferenceResult(response=mock_response)
    
    # Mock workspace lookup
    storage.connect.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = {"workspace_id": "w1"}
    
    engine = MemoryManager(storage, inference, "m", "p")
    
    run = AgentRun(session_id="s1", objective="obj")
    steps = [RunStep(run_id=run.id, reasoning="r", action=None, observation=None, status=StepStatus.COMPLETED)]
    
    memories = asyncio.run(engine.extract_and_store(run, steps))
    
    assert len(memories) == 2
    assert memories[0].content == "Fact A"
    assert memories[1].content == "Fact B"
    assert storage.create_memory.call_count == 2

def test_retrieve():
    storage = MagicMock()
    storage.list_memories.return_value = [
        {
            "id": "m1",
            "workspace_id": "w1",
            "session_id": "s1",
            "memory_type": "session",
            "content": "fact 1",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    
    engine = MemoryManager(storage, MagicMock(), "m", "p")
    memories = engine.retrieve("w1", "s1")
    
    assert len(memories) == 1
    assert memories[0].content == "fact 1"
    assert memories[0].memory_type == MemoryType.SESSION
