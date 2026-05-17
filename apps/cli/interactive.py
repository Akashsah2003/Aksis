from __future__ import annotations

import asyncio
from datetime import datetime

import typer

from apps.cli.state import runtime_engine, session_service, workspace_service


def start_interactive_session(
    path: str,
    model: str,
    provider: str,
    ollama_url: str,
    ollama_timeout_s: float,
    session_title: str | None = None,
) -> None:
    ws = workspace_service(path).open_workspace(path)
    title = session_title or f"Interactive Session {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    session = session_service(path).create_session(ws.id, title=title)
    engine = runtime_engine(
        path,
        provider_name=provider,
        model=model,
        ollama_url=ollama_url,
        ollama_timeout_s=ollama_timeout_s,
    )

    typer.echo(f"Session started: {session.id}")
    typer.echo("Type your objective and press Enter. Use /exit to quit.")

    while True:
        try:
            text = input("aksis> ").strip()
        except (EOFError, KeyboardInterrupt):
            typer.echo("\nExiting interactive session.")
            break

        if not text:
            continue
        if text.lower() in {"/exit", "exit", "quit"}:
            typer.echo("Exiting interactive session.")
            break
        if text.lower() in {"/help", "help"}:
            typer.echo("Commands: /help, /exit")
            continue

        run = asyncio.run(engine.execute(session.id, text))
        typer.echo(f"Run: {run.id} | Status: {run.status.value}")
        steps = engine.storage.list_run_steps(run.id)
        final_message = None
        for step in reversed(steps):
            if step.action and step.action.type == "final":
                if step.observation and "message" in step.observation:
                    final_message = step.observation["message"]
                break
        if final_message:
            typer.echo(final_message)
