import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from aksis.context.engine import ContextEngine
from aksis.inference.models import ChatMessage, ChatResponse
from aksis.inference.manager import InferenceResult

def test_estimate_tokens():
    engine = ContextEngine(MagicMock(), "m", "p")
    # 1 token = 4 chars
    msgs = [ChatMessage(role="user", content="abcd" * 100)] # 400 chars
    assert engine.estimate_tokens(msgs) == 100

def test_compact_no_op_if_under_budget():
    inference = AsyncMock()
    engine = ContextEngine(inference, "m", "p", max_tokens=1000)
    msgs = [ChatMessage(role="user", content="hello")]
    compacted = asyncio.run(engine.compact(msgs))
    assert compacted == msgs
    inference.generate.assert_not_called()

def test_compact_triggers_summarization():
    inference = AsyncMock()
    # Mock the summarization response
    mock_response = ChatResponse(message="Summary of old stuff")
    inference.generate.return_value = InferenceResult(response=mock_response)
    
    # 1 token = 4 chars. max_tokens = 10 -> budget is 40 chars.
    # Total messages here will definitely exceed 40 chars.
    engine = ContextEngine(inference, "model", "provider", max_tokens=10, keep_recent=1)
    
    # Setup messages: 4 fixed + some to summarize + 1 recent
    fixed = [ChatMessage(role="system", content=f"fixed_{i}") for i in range(4)]
    to_sum = [ChatMessage(role="user", content="very long message that exceeds budget " * 10)]
    recent = [ChatMessage(role="user", content="recent_message")]
    
    msgs = fixed + to_sum + recent
    
    compacted = asyncio.run(engine.compact(msgs))
    
    # Should be: 4 fixed + 1 summary + 1 recent
    assert len(compacted) == 6
    assert compacted[0:4] == fixed
    assert "PREVIOUS INTERACTION SUMMARY" in compacted[4].content
    assert "Summary of old stuff" in compacted[4].content
    assert compacted[5] == recent[0]
    inference.generate.assert_called_once()

def test_compact_handles_failure_gracefully():
    inference = AsyncMock()
    inference.generate.side_effect = Exception("Inference failed")
    
    # max_tokens=2 -> budget is 8 chars.
    # Total chars here will be around 20+, triggering compaction.
    engine = ContextEngine(inference, "m", "p", max_tokens=2, keep_recent=1)
    fixed = [ChatMessage(role="system", content=f"fixed_{i}") for i in range(4)]
    to_sum = [ChatMessage(role="user", content="long content to summarize")]
    recent = [ChatMessage(role="user", content="r")]
    
    msgs = fixed + to_sum + recent
    compacted = asyncio.run(engine.compact(msgs))
    
    assert len(compacted) == 6
    assert "Failed to summarize history" in compacted[4].content
