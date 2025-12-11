"""Environment generation using Claude API."""

import re
from dataclasses import dataclass

import anthropic

from vibe_rl.prompts.base import BASE_SYSTEM_PROMPT
from vibe_rl.prompts.tooluse import TOOLUSE_PROMPT
from vibe_rl.prompts.robotics import ROBOTICS_PROMPT
from vibe_rl.prompts.web import WEB_PROMPT


TEMPLATE_PROMPTS = {
    "tooluse": TOOLUSE_PROMPT,
    "robotics": ROBOTICS_PROMPT,
    "web": WEB_PROMPT,
}

# Keywords for auto-detecting template type
TEMPLATE_KEYWORDS = {
    "tooluse": ["tool", "api", "function", "call", "agent", "llm", "select tool", "tool use"],
    "robotics": ["robot", "arm", "joint", "gripper", "reach", "grasp", "motor", "sensor", "control"],
    "web": ["web", "browser", "click", "form", "page", "checkout", "login", "website", "button"],
}


@dataclass
class GenerationResult:
    """Result of environment generation."""

    code: str | None = None
    env_name: str | None = None
    template_used: str | None = None
    error: str | None = None


def detect_template(prompt: str) -> str:
    """Auto-detect the best template based on prompt keywords."""
    prompt_lower = prompt.lower()

    scores = {template: 0 for template in TEMPLATE_KEYWORDS}

    for template, keywords in TEMPLATE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in prompt_lower:
                scores[template] += 1

    # Return template with highest score, or tooluse as default
    best_template = max(scores, key=scores.get)
    if scores[best_template] == 0:
        return "tooluse"  # Default
    return best_template


def extract_env_name(code: str) -> str:
    """Extract environment class name from generated code."""
    match = re.search(r"class\s+(\w+)\s*\(\s*gym\.Env\s*\)", code)
    if match:
        return match.group(1)

    # Fallback: look for any class
    match = re.search(r"class\s+(\w+)", code)
    if match:
        return match.group(1)

    return "GeneratedEnv"


def clean_code(code: str) -> str:
    """Clean up generated code (remove markdown fences if present)."""
    # Remove markdown code fences
    code = re.sub(r"^```python\n?", "", code)
    code = re.sub(r"^```\n?", "", code)
    code = re.sub(r"\n?```$", "", code)

    return code.strip()


def generate_environment(prompt: str, template: str = "auto") -> GenerationResult:
    """Generate a gymnasium environment from a natural language prompt.

    Args:
        prompt: Natural language description of the environment
        template: Template type (tooluse, robotics, web, auto)

    Returns:
        GenerationResult with code and metadata
    """
    # Auto-detect template if needed
    if template == "auto":
        template = detect_template(prompt)

    # Build system prompt
    system_prompt = BASE_SYSTEM_PROMPT
    if template in TEMPLATE_PROMPTS:
        system_prompt += "\n\n" + TEMPLATE_PROMPTS[template]

    # Call Claude API
    try:
        client = anthropic.Anthropic()

        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=[
                {
                    "role": "user",
                    "content": f"Create a gymnasium RL environment for: {prompt}",
                }
            ],
            system=system_prompt,
        )

        # Extract code from response
        code = message.content[0].text
        code = clean_code(code)

        # Extract environment name
        env_name = extract_env_name(code)

        return GenerationResult(
            code=code,
            env_name=env_name,
            template_used=template,
        )

    except anthropic.APIError as e:
        return GenerationResult(error=f"API error: {e}")
    except Exception as e:
        return GenerationResult(error=f"Generation failed: {e}")
