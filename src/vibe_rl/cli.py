"""CLI entry point for vibe-rl."""

import os
import sys

import click
from rich.console import Console
from rich.panel import Panel

console = Console()


def check_api_key():
    """Check if ANTHROPIC_API_KEY is set, exit with helpful message if not."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        console.print(Panel(
            "[bold red]ANTHROPIC_API_KEY not found[/bold red]\n\n"
            "vibe-rl requires an Anthropic API key to generate environments.\n\n"
            "[bold]To get an API key:[/bold]\n"
            "  1. Go to [cyan]https://console.anthropic.com/[/cyan]\n"
            "  2. Sign up or log in\n"
            "  3. Navigate to API Keys\n"
            "  4. Create a new key\n\n"
            "[bold]To set the key:[/bold]\n"
            "  [dim]# Add to your shell profile (.bashrc, .zshrc, etc.)[/dim]\n"
            "  export ANTHROPIC_API_KEY='your-key-here'\n\n"
            "  [dim]# Or set it for this session only[/dim]\n"
            "  ANTHROPIC_API_KEY='your-key' rl generate \"your prompt\"",
            title="API Key Required",
            border_style="red",
        ))
        sys.exit(1)


HELP_TEXT = """
[bold cyan]vibe-rl[/bold cyan] - Generate RL environments from natural language

[bold]WORKFLOW[/bold]
  The typical workflow is: generate → test → improve → test → ...

[bold]COMMANDS[/bold]

  [cyan]rl generate <prompt>[/cyan]
    Generate a new gymnasium environment from a description.

    Examples:
      rl generate "tool use for booking flights with search and payment APIs"
      rl generate "robot arm reaching task" --template robotics
      rl generate "e-commerce checkout flow" --template web
      rl generate "agent that selects tools" --dry-run

    Options:
      -o, --output FILE      Save to specific file (default: auto-named)
      -t, --template TYPE    Force template: tooluse, robotics, web, auto
      --dry-run              Preview code without saving

  [cyan]rl test <file>[/cyan]
    Test an environment with random agent.

    Examples:
      rl test my_env.py
      rl test my_env.py --episodes 20
      rl test my_env.py --verbose
      rl test my_env.py --level sanity

    Options:
      -n, --episodes N       Number of episodes (default: 10)
      --level LEVEL          sanity (quick) or behavior (full)
      --verbose              Show per-episode details

  [cyan]rl improve <file> <prompt>[/cyan]
    Improve an existing environment based on feedback.

    Examples:
      rl improve my_env.py "make rewards more sparse"
      rl improve my_env.py "add penalty for repeated actions" --from-test
      rl improve my_env.py "simplify the observation space" --backup

    Options:
      --from-test            Include last test results in context
      --backup               Keep original as .backup file

  [cyan]rl repl[/cyan]
    Start interactive mode for iterative development.

    Example session:
      > generate "tool use for flight booking"
      > test
      > improve "reduce step penalty"
      > test
      > export ./my_envs/

[bold]TEMPLATES[/bold]

  [cyan]tooluse[/cyan]   - LLM agents selecting/executing tools (default)
  [cyan]robotics[/cyan]  - Robot control tasks (reaching, grasping)
  [cyan]web[/cyan]       - Web automation flows (checkout, forms)

  Templates are auto-detected from your prompt, or use --template to override.

[bold]EXAMPLES[/bold]

  [dim]# Generate a tool use environment[/dim]
  rl generate "agent that books hotels using search, filter, and booking tools"

  [dim]# Test it[/dim]
  rl test hotelbookingenv_env.py

  [dim]# Improve based on results[/dim]
  rl improve hotelbookingenv_env.py "episodes timeout too often, increase max steps"

  [dim]# Interactive session[/dim]
  rl repl

[bold]MORE INFO[/bold]

  Docs:   See docs/prd.md in the project
  Source: https://github.com/your-repo/vibe-rl
"""


@click.group(invoke_without_command=True)
@click.option("--help", "-h", is_flag=True, help="Show help")
@click.version_option()
@click.pass_context
def main(ctx, help):
    """vibe-rl: Generate RL environments from natural language."""
    if help or ctx.invoked_subcommand is None:
        console.print(HELP_TEXT)


@main.command(name="help")
def help_cmd():
    """Show detailed help and examples."""
    console.print(HELP_TEXT)


@main.command()
@click.argument("prompt")
@click.option("-o", "--output", help="Output file path (default: auto-generated)")
@click.option(
    "-t",
    "--template",
    type=click.Choice(["tooluse", "robotics", "web", "auto"]),
    default="auto",
    help="Environment template type",
)
@click.option("--dry-run", is_flag=True, help="Show generated code without saving")
def generate(prompt: str, output: str | None, template: str, dry_run: bool):
    """Generate an RL environment from a natural language prompt."""
    check_api_key()

    from vibe_rl.generator import generate_environment

    console.print(f"[bold blue]Generating environment...[/bold blue]")

    result = generate_environment(prompt, template=template)

    if result.error:
        console.print(f"[bold red]Error:[/bold red] {result.error}")
        raise SystemExit(1)

    if dry_run:
        console.print("\n[bold]Generated code:[/bold]\n")
        console.print(result.code)
        return

    output_path = output or f"{result.env_name.lower()}_env.py"
    with open(output_path, "w") as f:
        f.write(result.code)

    console.print(f"[bold green]✓[/bold green] Generated [cyan]{output_path}[/cyan]")
    console.print(f"  Environment: [bold]{result.env_name}[/bold]")
    console.print(f"  Template: {result.template_used}")
    console.print(f"\n[dim]Next:[/dim] rl test {output_path}")


@main.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("-n", "--episodes", default=10, help="Number of episodes to run")
@click.option(
    "--level",
    type=click.Choice(["sanity", "behavior"]),
    default="behavior",
    help="Test level",
)
@click.option("--verbose", is_flag=True, help="Show per-episode details")
def test(file: str, episodes: int, level: str, verbose: bool):
    """Test an RL environment file."""
    from vibe_rl.tester import test_environment

    console.print(f"[bold blue]Testing {file}...[/bold blue]\n")

    result = test_environment(file, num_episodes=episodes, level=level, verbose=verbose)

    if result.error:
        console.print(f"[bold red]✗ Error:[/bold red] {result.error}")
        raise SystemExit(1)

    # Sanity checks
    console.print("[bold]Sanity Checks:[/bold]")
    for check, passed in result.sanity_checks.items():
        if "_error" in check:
            continue
        icon = "[green]✓[/green]" if passed else "[red]✗[/red]"
        console.print(f"  {icon} {check}")

    if level == "sanity":
        return

    # Episode results
    console.print(f"\n[bold]Episode Results ({episodes} episodes):[/bold]")
    console.print(f"  Avg Reward:   [cyan]{result.avg_reward:.2f}[/cyan]")
    console.print(f"  Avg Steps:    [cyan]{result.avg_steps:.1f}[/cyan]")
    console.print(f"  Success Rate: [cyan]{result.success_rate:.0%}[/cyan]")
    console.print(f"  Termination:  [cyan]{result.termination_rate:.0%}[/cyan]")

    if verbose and result.episode_details:
        console.print("\n[bold]Per-Episode:[/bold]")
        for i, ep in enumerate(result.episode_details):
            console.print(f"  Episode {i+1}: reward={ep['reward']:.2f}, steps={ep['steps']}, done={ep['done']}")

    # Save results for improve command
    result.save(file)
    console.print(f"\n[dim]Next:[/dim] rl improve {file} \"<your feedback>\"")


@main.command()
@click.argument("file", type=click.Path(exists=True))
@click.argument("prompt")
@click.option("--from-test", is_flag=True, help="Include last test results in context")
@click.option("--backup", is_flag=True, help="Keep original file as .backup")
def improve(file: str, prompt: str, from_test: bool, backup: bool):
    """Improve an existing RL environment."""
    check_api_key()

    from vibe_rl.improver import improve_environment

    console.print(f"[bold blue]Improving {file}...[/bold blue]")

    result = improve_environment(file, prompt, use_test_results=from_test, backup=backup)

    if result.error:
        console.print(f"[bold red]Error:[/bold red] {result.error}")
        raise SystemExit(1)

    console.print(f"[bold green]✓[/bold green] Updated [cyan]{file}[/cyan]")
    if result.backup_path:
        console.print(f"  Backup: {result.backup_path}")
    console.print(f"\n[bold]Changes:[/bold]")
    console.print(f"  {result.summary}")
    console.print(f"\n[dim]Next:[/dim] rl test {file}")


@main.command()
@click.option("--working-dir", default="./vibe_envs", help="Directory for generated files")
def repl(working_dir: str):
    """Start interactive REPL mode."""
    check_api_key()

    from vibe_rl.repl import start_repl
    start_repl(working_dir)


if __name__ == "__main__":
    main()
