"""Command line interface for interacting with the guardrail pipeline."""

from __future__ import annotations

import json
import logging
import getpass
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
import ollama  # <--- NIEUW: Importeer Ollama voor de gratis lokale AI
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.history import FileHistory
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .logging_util import setup_logging
from .pipeline import GuardrailPipeline, PipelineResult, RuleMatch

app = typer.Typer(help="Professional CLI for evaluating prompts with guardrails.")
console = Console()
logger = logging.getLogger(__name__)


class CLIState:
    """Maintains shared state across CLI commands."""

    def __init__(self, rules_paths: list[Path], log_level: str) -> None:
        self.rules_paths = rules_paths  
        self.log_level = log_level
        self.pipeline: Optional[GuardrailPipeline] = None
        self.evaluation_history: list[PipelineResult] = []
        self.current_user = getpass.getuser()
        
        self.storage_path = Path("guardrail-resultaat.json")
        self.load_existing_history()

    def load_pipeline(self) -> None:
        self.pipeline = GuardrailPipeline.from_yaml(self.rules_paths)

    def load_existing_history(self) -> None:
        """Loads previous violations if the storage file exists."""
        if self.storage_path.exists():
            try:
                with self.storage_path.open("r", encoding="utf-8") as handle:
                    data = json.load(handle)
                    
                for item in data:
                    res = PipelineResult(prompt="[HISTORICAL_RECORD]", matches=[])
                    res.prompt_id = item.get("prompt_id", "UNKNOWN")
                    res.username = item.get("user", "UNKNOWN")
                    res.timestamp = item.get("timestamp", "UNKNOWN")
                    
                    # Reconstruct historical reasons as dummy RuleMatches
                    for reason in item.get("reasons", []):
                        res.matches.append(
                            RuleMatch(
                                rule_id="historical_log",
                                category="unknown",
                                severity="high",
                                explanation=reason,
                                match_text="[REDACTED]",
                                start=0,
                                end=0
                            )
                        )
                    self.evaluation_history.append(res)
                logger.info("Successfully loaded %d historical incidents.", len(self.evaluation_history))
            except Exception as exc:
                logger.warning("Could not load existing history file: %s", exc)


def _render_result(result: PipelineResult) -> None:
    if not result.is_blocked:
        console.print(
            Panel.fit(
                "Prompt is allowed", title="OK", border_style="green", highlight=True
            )
        )
        return

    table = Table(
        title="Blocked Prompt Detected",
        box=box.ROUNDED,
        show_lines=True,
        header_style="bold red",
    )
    table.add_column("Rule ID", style="cyan", no_wrap=True)
    table.add_column("Category", style="magenta")
    table.add_column("Severity", style="yellow")
    table.add_column("Match", style="white")
    table.add_column("Explanation", style="white")

    for match in result.matches:
        table.add_row(
            match.rule_id,
            match.category,
            match.severity.capitalize(),
            match.match_text,
            match.explanation,
        )

    highest_severity = result.highest_severity()
    console.print(
        Panel(
            table,
            title="BLOCKED",
            border_style="red",
            subtitle=f"Highest Severity: {highest_severity.upper()}" if highest_severity else "",
        )
    )


def _show_help() -> None:
    help_table = Table(title="Available Commands", box=box.SIMPLE_HEAVY)
    help_table.add_column("Command", style="cyan", justify="left")
    help_table.add_column("Description", style="white")
    help_table.add_row(":help", "Display this help screen")
    help_table.add_row(":reload", "Reload guardrail rules from the YAML file")
    help_table.add_row(":rules", "Show the path to the current rules file")
    help_table.add_row(":export", "Manually export the current history to JSON")
    help_table.add_row(":quit", "Exit the application")
    console.print(help_table)


def _export_result(history: list[PipelineResult], export_path: Path) -> None:
    if not history:
        return

    payload = []
    for result in history:
        prompt_id = getattr(result, "prompt_id", "UNKNOWN")
        username = getattr(result, "username", "UNKNOWN")
        timestamp = getattr(result, "timestamp", "UNKNOWN")
        reasons = [match.explanation for match in result.matches]

        payload.append({
            "prompt_id": prompt_id,
            "user": username,
            "timestamp": timestamp,
            "status": result.status,
            "reasons": reasons
        })

    export_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    console.print(f"[green]Audit log automatically updated at {export_path}[/green]")


def _create_session(history_file: Optional[Path]) -> PromptSession:
    completer = WordCompleter(":help :quit :reload :rules :export".split(), ignore_case=True)
    history = FileHistory(str(history_file)) if history_file else None
    return PromptSession(completer=completer, history=history)


@app.command()
def run(
    rules_path: list[Path] = typer.Option(
        [Path("rules_nl.yaml")],  
        "--rules-path",
        "-r",
        help="Path to the YAML file(s) containing guardrail rules. Can be specified multiple times.",
    ),
    log_level: str = typer.Option("INFO", help="Logging level (e.g., INFO or DEBUG)."),
    history_file: Optional[Path] = typer.Option(
        None,
        "--history-file",
        help="Optional file path to store interactive session prompt history.",
    ),
) -> None:
    """Starts the interactive CLI prompt interface with local AI integration."""

    setup_logging(level=log_level)
    state = CLIState(rules_paths=rules_path, log_level=log_level) 

    try:
        state.load_pipeline()
    except Exception as exc:
        logging.exception("Failed to load pipeline rules")
        console.print(f"[red]Failed to load rules: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    console.print(Panel.fit("Guardrail CLI started. Type :help for options.", border_style="blue"))

    session = _create_session(history_file)

    while True:
        try:
            user_input = session.prompt("prompt> ")
        except (KeyboardInterrupt, EOFError):
            _export_result(state.evaluation_history, state.storage_path)
            console.print("\n[cyan]Goodbye![/cyan]")
            break

        stripped = user_input.strip()
        if not stripped:
            continue

        if stripped.startswith(":"):
            command_raw = stripped[1:]
            parts = command_raw.split(maxsplit=1)
            command = parts[0].lower()

            if command in {"quit", "exit"}:
                _export_result(state.evaluation_history, state.storage_path)
                console.print("[cyan]Goodbye![/cyan]")
                break
            if command == "help":
                _show_help()
                continue
            if command == "reload":
                try:
                    state.load_pipeline()
                    console.print("[green]Rules reloaded successfully.[/green]")
                except Exception as exc:
                    logging.exception("Error reloading rules")
                    console.print(f"[red]Error reloading: {exc}[/red]")
                continue
            if command == "rules":
                console.print(f"Current rules file: {state.rules_path}")
                continue
            if command == "export":
                if len(parts) == 2:
                    export_path = Path(parts[1]).expanduser()
                else:
                    export_path = state.storage_path
                _export_result(state.evaluation_history, export_path)  
                continue

            console.print(f"[yellow]Unknown command: :{command}[/yellow]")
            continue

        assert state.pipeline is not None
        last_result = state.pipeline.evaluate(stripped)
        
        # Geef de visuele feedback over de controle (OK of BLOCKED tabel)
        _render_result(last_result)

        if last_result.is_blocked:
            prompt_id = f"REQ-{len(state.evaluation_history) + 1}"
            last_result.prompt_id = prompt_id
            last_result.username = state.current_user
            last_result.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # 1. Voeg toe aan de actieve geschiedenis in het geheugen
            state.evaluation_history.append(last_result)
            
            # 2. Schrijf de geschiedenis DIRECT weg naar het JSON-bestand
            _export_result(state.evaluation_history, state.storage_path)
            
            console.print("[yellow]⚠️ Prompt geblokkeerd; niet verzonden naar AI.[/yellow]\n")
        
        else:
            # --- NIEUW: ALS DE PROMPT GOEDGEKEURD IS, GAAN WE NAAR OLLAMA ---
            console.print("[dim]Bezig met genereren van AI antwoord via Ollama...[/dim]")
            try:
                # We sturen de veilige prompt naar je lokale 'phi3' model (of pas aan naar 'llama3')
                response = ollama.chat(model='phi3', messages=[
                    {'role': 'user', 'content': stripped}
                ])
                
                ai_output = response['message']['content']
                
                # Toon het antwoord in een mooi paars Rich paneel
                console.print(
                    Panel(
                        ai_output,
                        title="🤖 AI Antwoord (Ollama)",
                        border_style="purple",
                        box=box.ROUNDED
                    )
                )
                console.print() # Witregel voor leesbaarheid
                
            except Exception as ai_error:
                console.print(
                    f"[bold red]AI Fout:[/bold red] Kon niet praten met Ollama.\n"
                    f"[dim]Tip: Staat de Ollama applicatie aan en heb je het model gedownload? ({ai_error})[/dim]\n"
                )

def main() -> None:
    """CLI entrypoint for console scripts."""
    app()


if __name__ == "__main__":
    main()