"""Prompt templates for environment generation."""

from vibe_rl.prompts.base import BASE_SYSTEM_PROMPT
from vibe_rl.prompts.tooluse import TOOLUSE_PROMPT
from vibe_rl.prompts.robotics import ROBOTICS_PROMPT
from vibe_rl.prompts.web import WEB_PROMPT

__all__ = ["BASE_SYSTEM_PROMPT", "TOOLUSE_PROMPT", "ROBOTICS_PROMPT", "WEB_PROMPT"]
