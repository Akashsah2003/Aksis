from __future__ import annotations

from aksis.prompts.runtime import PROMPT_VERSION, RuntimePromptFactory


def test_runtime_prompt_factory_builds_modular_bundle() -> None:
    factory = RuntimePromptFactory()
    bundle = factory.build(
        objective="Read README.md and summarize it",
        available_tools=["read_file", "grep"],
        context="workspace: demo",
    )

    assert bundle.version == PROMPT_VERSION
    assert "Objective:" in bundle.task_prompt
    assert "Context:" in bundle.context_prompt
    assert "Tools available:" in bundle.tool_prompt
    assert "tool_call" in bundle.system_prompt
