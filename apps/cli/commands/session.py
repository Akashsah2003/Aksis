from __future__ import annotations

import typer

from apps.cli.state import session_service, workspace_service

app = typer.Typer(help="Session management.")


@app.command("new")
def new_session(
    title: str = typer.Argument(..., help="Session title/objective."),
    path: str = typer.Option(".", "--path", help="Workspace root path."),
) -> None:
    ws = workspace_service(path).open_workspace(path)
    session = session_service(path).create_session(ws.id, title=title)
    typer.echo(f"Session created: {session.id}")
    typer.echo(f"Title: {session.title}")


@app.command("list")
def list_sessions(
    path: str = typer.Option(".", "--path", help="Workspace root path."),
    limit: int = typer.Option(20, "--limit", min=1, max=200),
) -> None:
    ws = workspace_service(path).open_workspace(path)
    sessions = session_service(path).list_sessions(ws.id, limit=limit)
    if not sessions:
        typer.echo("No sessions found.")
        return
    for s in sessions:
        typer.echo(f"{s.id} | {s.status} | {s.title}")
