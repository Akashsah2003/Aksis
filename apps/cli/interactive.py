from __future__ import annotations

import asyncio
import time
from datetime import datetime

import typer
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.status import Status
from rich.table import Table

from apps.cli.state import runtime_engine, session_service, workspace_service

console = Console()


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

    console.print(Panel(f"Session started: [bold green]{session.id}[/bold green]\nModel: [cyan]{model}[/cyan]", title="Aksis Runtime"))
    console.print("Type your objective and press Enter. Use [bold red]/exit[/bold red] to quit.")

    while True:
        try:
            text = console.input("[bold blue]aksis>[/bold blue] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\nExiting interactive session.")
            break

        if not text:
            continue
        if text.lower() in {"/exit", "exit", "quit"}:
            console.print("Exiting interactive session.")
            break
        if text.lower() in {"/help", "help"}:
            console.print("Commands: /help, /exit")
            continue

        with Live(Status("Processing objective...", console=console), refresh_per_second=4) as live:
            last_event_time = time.perf_counter()
            step_count = 0

            def on_event(event: dict) -> None:
                nonlocal last_event_time, step_count
                now = time.perf_counter()
                duration = now - last_event_time
                last_event_time = now

                etype = event["type"]
                if etype == "step_start":
                    step_count += 1
                    live.update(Status(f"Step {step_count}: Thinking...", console=console))
                elif etype == "tool_start":
                    tool = event["tool"]
                    live.update(Status(f"Step {step_count}: Executing [bold cyan]{tool}[/bold cyan]...", console=console))
                elif etype == "tool_end":
                    tool = event["tool"]
                    success = "✅" if event["success"] else "❌"
                    console.print(f"  {success} [cyan]{tool}[/cyan] completed in [bold white]{duration:.2f}s[/bold white]")
                elif etype == "thought_end":
                    action = event["action"]
                    if action.type == "tool_call":
                        # We don't print anything here, tool_start will follow
                        pass
                elif etype == "error":
                    console.print(f"  [bold red]Error:[/bold red] {event['message']}")

            run = asyncio.run(engine.execute(session.id, text, on_event=on_event))
            
            live.update(f"Run {run.id} finished with status: [bold]{run.status.value}[/bold]")
            
        steps = engine.storage.list_run_steps(run.id)
        final_message = None
        for step in reversed(steps):
            if step.action and step.action.type == "final":
                if step.observation and "message" in step.observation:
                    final_message = step.observation["message"]
                break
        
        if final_message:
            console.print(Panel(final_message, title="Final Response"))
