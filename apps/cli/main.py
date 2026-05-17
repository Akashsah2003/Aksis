from __future__ import annotations

import typer

from apps.cli.commands.run import run_objective
from apps.cli.commands.session import app as session_app
from apps.cli.commands.workspace import app as workspace_app
from apps.cli.interactive import start_interactive_session

app = typer.Typer(help="Aksis local-first AI runtime CLI.")
app.add_typer(workspace_app, name="workspace")
app.add_typer(session_app, name="session")
app.command("run")(run_objective)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    path: str = typer.Option(".", "--path", help="Workspace root path."),
    model: str = typer.Option("qwen2.5-coder:7b", "--model", help="Local model name."),
    provider: str = typer.Option("ollama", "--provider", help="Provider name."),
    ollama_url: str = typer.Option("http://localhost:11434", "--ollama-url", help="Ollama base URL."),
    ollama_timeout_s: float = typer.Option(180.0, "--ollama-timeout-s", help="Ollama request timeout in seconds."),
    session_title: str | None = typer.Option(None, "--session-title", help="Optional interactive session title."),
) -> None:
    if ctx.invoked_subcommand is not None:
        return
    start_interactive_session(
        path=path,
        model=model,
        provider=provider,
        ollama_url=ollama_url,
        ollama_timeout_s=ollama_timeout_s,
        session_title=session_title,
    )


if __name__ == "__main__":
    app()
