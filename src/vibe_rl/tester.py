"""Environment testing functionality."""

import importlib.util
import json
import sys
import traceback
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class TestResult:
    """Result of environment testing."""

    sanity_checks: dict = field(default_factory=dict)
    avg_reward: float = 0.0
    avg_steps: float = 0.0
    success_rate: float = 0.0
    termination_rate: float = 0.0
    episode_details: list = field(default_factory=list)
    error: str | None = None

    def save(self, env_file: str):
        """Save test results for use by improve command."""
        results_file = Path(env_file).with_suffix(".test_results.json")
        data = {
            "sanity_checks": self.sanity_checks,
            "avg_reward": self.avg_reward,
            "avg_steps": self.avg_steps,
            "success_rate": self.success_rate,
            "termination_rate": self.termination_rate,
            "episode_details": self.episode_details,
        }
        with open(results_file, "w") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, env_file: str) -> "TestResult | None":
        """Load previous test results if available."""
        results_file = Path(env_file).with_suffix(".test_results.json")
        if not results_file.exists():
            return None
        try:
            with open(results_file) as f:
                data = json.load(f)
            return cls(**data)
        except Exception:
            return None


def load_env_class(file_path: str):
    """Dynamically load the environment class from a file."""
    path = Path(file_path).resolve()

    # Load the module
    spec = importlib.util.spec_from_file_location("env_module", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules["env_module"] = module
    spec.loader.exec_module(module)

    # Find the gym.Env subclass
    import gymnasium as gym

    env_class = None
    for name in dir(module):
        obj = getattr(module, name)
        if isinstance(obj, type) and issubclass(obj, gym.Env) and obj is not gym.Env:
            env_class = obj
            break

    if env_class is None:
        raise ValueError("No gym.Env subclass found in file")

    return env_class


def run_sanity_checks(env_class) -> dict:
    """Run basic sanity checks on the environment."""
    checks = {}

    # Check 1: Can instantiate
    try:
        env = env_class()
        checks["instantiation"] = True
    except Exception as e:
        checks["instantiation"] = False
        checks["instantiation_error"] = str(e)
        return checks

    # Check 2: Has required attributes
    checks["has_observation_space"] = hasattr(env, "observation_space")
    checks["has_action_space"] = hasattr(env, "action_space")

    # Check 3: Reset works
    try:
        obs, info = env.reset()
        checks["reset_works"] = True
        checks["reset_returns_tuple"] = isinstance(obs, (dict, tuple)) or hasattr(obs, "__array__")
    except Exception as e:
        checks["reset_works"] = False
        checks["reset_error"] = str(e)
        return checks

    # Check 4: Observation matches space
    try:
        checks["obs_matches_space"] = env.observation_space.contains(obs)
    except Exception:
        checks["obs_matches_space"] = False

    # Check 5: Step works with sampled action
    try:
        action = env.action_space.sample()
        result = env.step(action)
        checks["step_works"] = True
        checks["step_returns_5_tuple"] = len(result) == 5
    except Exception as e:
        checks["step_works"] = False
        checks["step_error"] = str(e)

    # Cleanup
    try:
        env.close()
    except Exception:
        pass

    return checks


def run_episodes(env_class, num_episodes: int = 10, max_steps: int = 1000, verbose: bool = False) -> dict:
    """Run random agent episodes and collect statistics."""
    episode_details = []
    total_rewards = []
    total_steps = []
    successes = 0
    terminations = 0

    env = env_class()

    for ep in range(num_episodes):
        obs, info = env.reset()
        episode_reward = 0
        steps = 0
        done = False

        while not done and steps < max_steps:
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            episode_reward += reward
            steps += 1
            done = terminated or truncated

        total_rewards.append(episode_reward)
        total_steps.append(steps)

        if terminated:
            terminations += 1
            if episode_reward > 0:  # Heuristic: positive reward = success
                successes += 1

        episode_details.append({
            "episode": ep + 1,
            "reward": episode_reward,
            "steps": steps,
            "done": done,
            "terminated": terminated,
        })

    env.close()

    return {
        "avg_reward": sum(total_rewards) / len(total_rewards),
        "avg_steps": sum(total_steps) / len(total_steps),
        "success_rate": successes / num_episodes,
        "termination_rate": terminations / num_episodes,
        "episode_details": episode_details,
    }


def test_environment(
    file_path: str,
    num_episodes: int = 10,
    level: str = "behavior",
    verbose: bool = False,
) -> TestResult:
    """Test a gymnasium environment file.

    Args:
        file_path: Path to the environment Python file
        num_episodes: Number of episodes to run
        level: Test level (sanity, behavior)
        verbose: Whether to show detailed output

    Returns:
        TestResult with all test data
    """
    result = TestResult()

    # Load environment class
    try:
        env_class = load_env_class(file_path)
    except Exception as e:
        result.error = f"Failed to load environment: {e}\n{traceback.format_exc()}"
        return result

    # Run sanity checks
    result.sanity_checks = run_sanity_checks(env_class)

    # Check if sanity passed
    critical_checks = ["instantiation", "reset_works", "step_works"]
    for check in critical_checks:
        if not result.sanity_checks.get(check, False):
            if level == "sanity":
                return result
            result.error = f"Sanity check failed: {check}"
            return result

    if level == "sanity":
        return result

    # Run episodes
    try:
        episode_data = run_episodes(env_class, num_episodes=num_episodes, verbose=verbose)
        result.avg_reward = episode_data["avg_reward"]
        result.avg_steps = episode_data["avg_steps"]
        result.success_rate = episode_data["success_rate"]
        result.termination_rate = episode_data["termination_rate"]
        result.episode_details = episode_data["episode_details"]
    except Exception as e:
        result.error = f"Episode execution failed: {e}\n{traceback.format_exc()}"

    return result
