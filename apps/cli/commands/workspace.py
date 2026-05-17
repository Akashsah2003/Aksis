from __future__ import annotations

import typer

from apps.cli.state import workspace_service

app = typer.Typer(help="Workspace management.")


@app.command("open")
def open_workspace(
    path: str = typer.Argument(".", help="Repository/workspace root path."),
    name: str | None = typer.Option(None, "--name", help="Optional workspace name."),
) -> None:
    service = workspace_service(path)
    workspace = service.open_workspace(path, name=name)
    typer.echo(f"Workspace ready: {workspace.name} ({workspace.id})")
    typer.echo(f"Root: {workspace.root_path}")
