# vibe-rl

Generate, test, and improve RL environments from natural language.

## Installation

```bash
cd vibe-rl
pip install -e .
```

Requires `ANTHROPIC_API_KEY` environment variable.

## Usage

### Generate an environment

```bash
rl generate "create environment for tool use: agent books flights using search and booking APIs"
```

### Test an environment

```bash
rl test flight_booking_env.py
```

### Improve an environment

```bash
rl improve flight_booking_env.py "reduce step penalty, add bonus for using fewer tools"
```

### Interactive REPL

```bash
rl repl
```

```
vibe-rl> generate "tool use for flight booking"
✓ Generated flightbookingenv_env.py

vibe-rl (flightbookingenv_env.py)> test
Running 10 episodes...
Avg Reward: -23.4 | Success: 0% | Avg steps: 50

vibe-rl (flightbookingenv_env.py)> improve "make rewards more sparse"
✓ Updated flightbookingenv_env.py

vibe-rl (flightbookingenv_env.py)> test
Avg Reward: -8.2 | Success: 30% | Avg steps: 32
```

## Templates

The tool auto-detects environment type from your prompt:

- **tooluse**: LLM agents selecting and executing tools
- **robotics**: Robot control tasks
- **web**: Web automation flows

Or specify explicitly:

```bash
rl generate "arm reaching task" --template robotics
```

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src/
```
