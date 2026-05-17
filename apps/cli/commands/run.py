from __future__ import annotations

import asyncio

import typer

from apps.cli.state import runtime_engine, session_service, workspace_service

def run_objective(
    objective: str = typer.Argument(..., help="Objective to execute."),
    path: str = typer.Option(".", "--path", help="Workspace root path."),
    session_title: str = typer.Option("CLI Run", "--session-title", help="Session title."),
    model: str = typer.Option("qwen2.5-coder:7b", "--model", help="Local model name."),
    provider: str = typer.Option("ollama", "--provider", help="Provider name."),
    ollama_url: str = typer.Option("http://localhost:11434", "--ollama-url", help="Ollama base URL."),
    ollama_timeout_s: float = typer.Option(180.0, "--ollama-timeout-s", help="Ollama request timeout in seconds."),
) -> None:
    ws = workspace_service(path).open_workspace(path)
    session = session_service(path).create_session(ws.id, title=session_title)
    engine = runtime_engine(
        path,
        provider_name=provider,
        model=model,
        ollama_url=ollama_url,
        ollama_timeout_s=ollama_timeout_s,
    )
    run = asyncio.run(engine.execute(session.id, objective))
    typer.echo(f"Run: {run.id}")
    typer.echo(f"Session: {session.id}")
    typer.echo(f"Status: {run.status.value}")
