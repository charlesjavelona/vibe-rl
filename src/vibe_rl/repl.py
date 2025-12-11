"""Interactive REPL mode for vibe-rl."""

import os
from pathlib import Path

from rich.console import Console
from rich.prompt import Prompt

from vibe_rl.generator import generate_environment
from vibe_rl.tester import test_environment
from vibe_rl.improver import improve_environment

console = Console()


class ReplState:
    """State for the REPL session."""

    def __init__(self, working_dir: str):
        self.working_dir = Path(working_dir)
        self.working_dir.mkdir(parents=True, exist_ok=True)
        self.current_file: str | None = None
        self.history: list[str] = []

    def get_current_path(self) -> Path | None:
        if self.current_file:
            return self.working_dir / self.current_file
        return None


def print_help():
    """Print REPL help."""
    console.print("""
[bold]vibe-rl REPL Commands:[/bold]

  [cyan]generate[/cyan] <prompt>  Generate a new environment
  [cyan]test[/cyan]              Test the current environment
  [cyan]improve[/cyan] <prompt>  Improve the current environment
  [cyan]load[/cyan] <file>       Load an existing environment
  [cyan]list[/cyan]              List environments in working directory
  [cyan]show[/cyan]              Show current environment code
  [cyan]export[/cyan] <path>     Export current environment to path
  [cyan]help[/cyan]              Show this help
  [cyan]quit[/cyan]              Exit REPL
""")


def cmd_generate(state: ReplState, prompt: str):
    """Generate a new environment."""
    if not prompt:
        console.print("[red]Usage: generate <prompt>[/red]")
        return

    console.print("[bold blue]Generating environment...[/bold blue]")
    result = generate_environment(prompt)

    if result.error:
        console.print(f"[red]Error: {result.error}[/red]")
        return

    # Save to working directory
    filename = f"{result.env_name.lower()}_env.py"
    filepath = state.working_dir / filename

    with open(filepath, "w") as f:
        f.write(result.code)

    state.current_file = filename
    console.print(f"[green]✓[/green] Generated [cyan]{filename}[/cyan]")
    console.print(f"  Environment: [bold]{result.env_name}[/bold]")
    console.print(f"  Template: {result.template_used}")


def cmd_test(state: ReplState, args: str):
    """Test the current environment."""
    if not state.current_file:
        console.print("[red]No environment loaded. Use 'generate' or 'load' first.[/red]")
        return

    filepath = state.get_current_path()
    console.print(f"[bold blue]Testing {state.current_file}...[/bold blue]\n")

    # Parse episodes from args
    episodes = 10
    if args:
        try:
            episodes = int(args)
        except ValueError:
            pass

    result = test_environment(str(filepath), num_episodes=episodes)

    if result.error:
        console.print(f"[red]Error: {result.error}[/red]")
        return

    # Sanity checks
    console.print("[bold]Sanity Checks:[/bold]")
    for check, passed in result.sanity_checks.items():
        if "_error" in check:
            continue
        icon = "[green]✓[/green]" if passed else "[red]✗[/red]"
        console.print(f"  {icon} {check}")

    # Episode results
    console.print(f"\n[bold]Episode Results ({episodes} episodes):[/bold]")
    console.print(f"  Avg Reward:   [cyan]{result.avg_reward:.2f}[/cyan]")
    console.print(f"  Avg Steps:    [cyan]{result.avg_steps:.1f}[/cyan]")
    console.print(f"  Success Rate: [cyan]{result.success_rate:.0%}[/cyan]")
    console.print(f"  Termination:  [cyan]{result.termination_rate:.0%}[/cyan]")

    # Save results
    result.save(str(filepath))


def cmd_improve(state: ReplState, prompt: str):
    """Improve the current environment."""
    if not state.current_file:
        console.print("[red]No environment loaded. Use 'generate' or 'load' first.[/red]")
        return

    if not prompt:
        console.print("[red]Usage: improve <what to change>[/red]")
        return

    filepath = state.get_current_path()
    console.print(f"[bold blue]Improving {state.current_file}...[/bold blue]")

    result = improve_environment(str(filepath), prompt, use_test_results=True)

    if result.error:
        console.print(f"[red]Error: {result.error}[/red]")
        return

    console.print(f"[green]✓[/green] Updated [cyan]{state.current_file}[/cyan]")
    console.print(f"  {result.summary}")


def cmd_load(state: ReplState, filename: str):
    """Load an existing environment."""
    if not filename:
        console.print("[red]Usage: load <filename>[/red]")
        return

    # Check in working directory
    filepath = state.working_dir / filename
    if not filepath.exists():
        # Try as absolute path
        filepath = Path(filename)

    if not filepath.exists():
        console.print(f"[red]File not found: {filename}[/red]")
        return

    # Copy to working directory if needed
    if filepath.parent != state.working_dir:
        import shutil
        dest = state.working_dir / filepath.name
        shutil.copy(filepath, dest)
        state.current_file = filepath.name
    else:
        state.current_file = filename

    console.print(f"[green]✓[/green] Loaded [cyan]{state.current_file}[/cyan]")


def cmd_list(state: ReplState):
    """List environments in working directory."""
    files = list(state.working_dir.glob("*_env.py"))

    if not files:
        console.print("[dim]No environments in working directory.[/dim]")
        return

    console.print(f"[bold]Environments in {state.working_dir}:[/bold]")
    for f in files:
        marker = " [cyan](current)[/cyan]" if f.name == state.current_file else ""
        console.print(f"  {f.name}{marker}")


def cmd_show(state: ReplState):
    """Show current environment code."""
    if not state.current_file:
        console.print("[red]No environment loaded.[/red]")
        return

    filepath = state.get_current_path()
    code = filepath.read_text()

    console.print(f"\n[bold]{state.current_file}:[/bold]\n")
    console.print(code)


def cmd_export(state: ReplState, path: str):
    """Export current environment to a path."""
    if not state.current_file:
        console.print("[red]No environment loaded.[/red]")
        return

    if not path:
        console.print("[red]Usage: export <path>[/red]")
        return

    import shutil
    src = state.get_current_path()
    dest = Path(path)

    if dest.is_dir():
        dest = dest / state.current_file

    shutil.copy(src, dest)
    console.print(f"[green]✓[/green] Exported to [cyan]{dest}[/cyan]")


def start_repl(working_dir: str):
    """Start the interactive REPL."""
    state = ReplState(working_dir)

    console.print("[bold]vibe-rl[/bold] interactive mode")
    console.print(f"Working directory: [cyan]{state.working_dir}[/cyan]")
    console.print("Type [cyan]help[/cyan] for commands, [cyan]quit[/cyan] to exit.\n")

    while True:
        try:
            # Build prompt
            prompt_prefix = "vibe-rl"
            if state.current_file:
                prompt_prefix = f"vibe-rl ({state.current_file})"

            user_input = Prompt.ask(f"[bold green]{prompt_prefix}[/bold green]")

            if not user_input.strip():
                continue

            # Parse command
            parts = user_input.strip().split(maxsplit=1)
            cmd = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""

            # Execute command
            if cmd in ("quit", "exit", "q"):
                console.print("[dim]Goodbye![/dim]")
                break
            elif cmd == "help":
                print_help()
            elif cmd == "generate":
                cmd_generate(state, args)
            elif cmd == "test":
                cmd_test(state, args)
            elif cmd == "improve":
                cmd_improve(state, args)
            elif cmd == "load":
                cmd_load(state, args)
            elif cmd == "list":
                cmd_list(state)
            elif cmd == "show":
                cmd_show(state)
            elif cmd == "export":
                cmd_export(state, args)
            else:
                console.print(f"[red]Unknown command: {cmd}[/red]")
                console.print("Type [cyan]help[/cyan] for available commands.")

        except KeyboardInterrupt:
            console.print("\n[dim]Use 'quit' to exit.[/dim]")
        except EOFError:
            console.print("\n[dim]Goodbye![/dim]")
            break
