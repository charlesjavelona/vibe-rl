"""Environment improvement functionality."""

import shutil
from dataclasses import dataclass
from pathlib import Path

import anthropic

from vibe_rl.prompts.base import IMPROVEMENT_PROMPT
from vibe_rl.tester import TestResult


@dataclass
class ImprovementResult:
    """Result of environment improvement."""

    code: str | None = None
    summary: str | None = None
    backup_path: str | None = None
    error: str | None = None


def format_test_results(test_result: TestResult | None) -> str:
    """Format test results for inclusion in prompt."""
    if test_result is None:
        return "No test results available."

    lines = [
        f"Average Reward: {test_result.avg_reward:.2f}",
        f"Average Steps: {test_result.avg_steps:.1f}",
        f"Success Rate: {test_result.success_rate:.0%}",
        f"Termination Rate: {test_result.termination_rate:.0%}",
        "",
        "Sanity Checks:",
    ]

    for check, passed in test_result.sanity_checks.items():
        status = "PASS" if passed else "FAIL"
        lines.append(f"  - {check}: {status}")

    if test_result.episode_details:
        lines.append("")
        lines.append("Episode Details:")
        for ep in test_result.episode_details[:5]:  # Show first 5
            lines.append(f"  - Episode {ep['episode']}: reward={ep['reward']:.2f}, steps={ep['steps']}")

    return "\n".join(lines)


def summarize_changes(old_code: str, new_code: str) -> str:
    """Generate a brief summary of what changed."""
    # Simple heuristic: count line changes
    old_lines = set(old_code.strip().split("\n"))
    new_lines = set(new_code.strip().split("\n"))

    added = len(new_lines - old_lines)
    removed = len(old_lines - new_lines)

    return f"Modified environment ({added} lines added, {removed} lines removed)"


def improve_environment(
    file_path: str,
    prompt: str,
    use_test_results: bool = False,
    backup: bool = False,
) -> ImprovementResult:
    """Improve an existing environment based on user feedback.

    Args:
        file_path: Path to the environment Python file
        prompt: User's improvement request
        use_test_results: Whether to include last test results
        backup: Whether to create a backup of the original

    Returns:
        ImprovementResult with updated code and metadata
    """
    path = Path(file_path)

    # Read current code
    try:
        current_code = path.read_text()
    except Exception as e:
        return ImprovementResult(error=f"Failed to read file: {e}")

    # Load test results if requested
    test_results_str = "Not requested."
    if use_test_results:
        test_result = TestResult.load(file_path)
        test_results_str = format_test_results(test_result)

    # Build improvement prompt
    full_prompt = IMPROVEMENT_PROMPT.format(
        current_code=current_code,
        test_results=test_results_str,
        user_prompt=prompt,
    )

    # Call Claude API
    try:
        client = anthropic.Anthropic()

        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=[
                {
                    "role": "user",
                    "content": full_prompt,
                }
            ],
        )

        new_code = message.content[0].text

        # Clean up code (remove markdown if present)
        import re
        new_code = re.sub(r"^```python\n?", "", new_code)
        new_code = re.sub(r"^```\n?", "", new_code)
        new_code = re.sub(r"\n?```$", "", new_code)
        new_code = new_code.strip()

    except anthropic.APIError as e:
        return ImprovementResult(error=f"API error: {e}")
    except Exception as e:
        return ImprovementResult(error=f"Improvement failed: {e}")

    # Create backup if requested
    backup_path = None
    if backup:
        backup_path = str(path.with_suffix(".py.backup"))
        shutil.copy(path, backup_path)

    # Write updated code
    try:
        path.write_text(new_code)
    except Exception as e:
        return ImprovementResult(error=f"Failed to write file: {e}")

    # Generate summary
    summary = summarize_changes(current_code, new_code)

    return ImprovementResult(
        code=new_code,
        summary=summary,
        backup_path=backup_path,
    )
