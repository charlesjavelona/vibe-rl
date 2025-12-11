# Technical PRD: vibe-rl

## CLI Tool for RL Environment Generation

### Overview

**Goal**: A CLI tool that generates, tests, and iteratively improves Gymnasium-compatible RL environments from natural language prompts.

**Primary Use Cases**:
- Tool use environments (LLM agents selecting/executing tools)
- Robotics environments (control tasks, sim-to-real)
- Web automation environments (state machine flows)

**Core Loop**:
```
Generate → Test → Improve → Test → ... → Export
```

---

## What We're Building

### Feature 1: Environment Generation

**Command**:
```bash
rl generate "create environment for tool use: agent books flights using search and booking APIs"
```

**Output**:
- Gymnasium-compatible Python file
- Includes: observation_space, action_space, step(), reset()
- Docstrings explaining states, actions, rewards

**Implementation**:
- Claude API call with specialized system prompt
- Template-aware generation (tool-use vs robotics vs web)
- Outputs to local .py file

### Feature 2: Environment Testing

**Command**:
```bash
rl test env.py
```

**What it does**:
- Imports the generated environment
- Runs sanity checks (spaces valid, methods work)
- Executes N episodes with random agent
- Reports: avg reward, episode lengths, termination rate

**Test Levels**:
| Level | Check | Time |
|-------|-------|------|
| Sanity | reset()/step() don't crash, spaces valid | <1s |
| Behavior | Random agent runs, episodes terminate | ~10s |
| Learnability | (Future) Quick training check | ~5min |

**Implementation**:
- Runs in user's local Python environment
- No Docker/sandbox (user runs their own generated code)
- Uses their installed dependencies (gymnasium, robotics libs, etc.)

### Feature 3: Environment Improvement

**Command**:
```bash
rl improve env.py "reduce step penalty, add bonus for using fewer tools"
```

**What it does**:
- Reads current environment code
- Reads last test results (if available)
- Sends to Claude with improvement prompt
- Overwrites or creates new version

**Modes**:
- Manual: User specifies what to change
- Auto-suggest: Based on test results (e.g., "episodes timing out" → suggest fixes)

### Feature 4: Interactive REPL (Optional)

**Command**:
```bash
rl
```

**Interactive session**:
```
vibe-rl> generate "tool use for flight booking"
✓ Generated flight_booking_env.py

vibe-rl> test
Running 10 episodes...
Avg reward: -23.4 | Success: 0% | Avg steps: 50 (timeout)

vibe-rl> improve "agent times out, make search action return results faster"
✓ Updated flight_booking_env.py

vibe-rl> test
Avg reward: -8.2 | Success: 30% | Avg steps: 32

vibe-rl> export ./my_envs/
✓ Exported to ./my_envs/flight_booking_env.py
```

---

## Technical Architecture

### System Components

```
┌─────────────────────────────────────────────────────┐
│                    vibe-rl CLI                      │
├─────────────────────────────────────────────────────┤
│  Commands:                                          │
│    generate <prompt> [-o file] [--template type]    │
│    test <file> [--episodes N]                       │
│    improve <file> <prompt> [--from-test]            │
│    repl (interactive mode)                          │
├─────────────────────────────────────────────────────┤
│  Core Modules:                                      │
│    generator.py   - Claude API + prompt engineering │
│    tester.py      - Environment validation & runs   │
│    improver.py    - Iterative refinement logic      │
│    prompts/       - System prompts per env type     │
└─────────────────────────────────────────────────────┘
                        │
                        ▼
              ┌─────────────────┐
              │   Claude API    │
              │  (sonnet 4.5)   │
              └─────────────────┘
```

### No Docker/Sandbox Required

The original PRD required Docker for sandboxing because:
- Web app executing untrusted user code

This CLI version doesn't need it because:
- User generates code locally
- User executes their own code
- Runs in user's Python environment (with their deps)

### File Structure

```
vibe-rl/
├── src/
│   └── vibe_rl/
│       ├── __init__.py
│       ├── cli.py           # Click/Typer CLI entry point
│       ├── generator.py     # Code generation logic
│       ├── tester.py        # Environment testing
│       ├── improver.py      # Improvement loop
│       └── prompts/
│           ├── base.py      # Shared prompt components
│           ├── tooluse.py   # Tool use env prompts
│           ├── robotics.py  # Robotics env prompts
│           └── web.py       # Web automation prompts
├── docs/
│   └── prd.md
├── tests/
├── pyproject.toml
└── README.md
```

---

## Prompt Engineering

### System Prompt Structure

```
[Base gymnasium knowledge]
+
[Environment type specific] (tool-use / robotics / web)
+
[User's natural language description]
=
[Generated environment code]
```

### Tool Use Environment Template

For tool use scenarios, environments should model:

```python
observation_space:
  - current_state: where in the task flow
  - last_tool_result: output from previous tool call
  - available_tools: which tools can be called
  - task_context: relevant info (e.g., user query)

action_space:
  - tool_selection: which tool to call
  - tool_arguments: parameters for the tool

rewards:
  - +N: task completion
  - -1: per step (encourages efficiency)
  - -M: invalid tool call
  - +small: intermediate progress

termination:
  - task completed successfully
  - max steps reached
  - unrecoverable error
```

### Robotics Environment Template

For robotics scenarios:

```python
observation_space:
  - joint_positions / velocities
  - end_effector_pose
  - sensor_readings
  - goal_state

action_space:
  - joint_torques / velocities (continuous)
  - or discrete action primitives

rewards:
  - distance to goal
  - energy penalty
  - success bonus
```

---

## CLI Specification

### Commands

**generate**
```bash
rl generate <prompt> [options]

Options:
  -o, --output FILE      Output file path (default: auto-generated name)
  -t, --template TYPE    Environment template: tooluse, robotics, web (default: auto-detect)
  --dry-run              Show generated code without saving
```

**test**
```bash
rl test <file> [options]

Options:
  -n, --episodes N       Number of episodes to run (default: 10)
  --level LEVEL          Test level: sanity, behavior (default: behavior)
  --verbose              Show per-episode details
```

**improve**
```bash
rl improve <file> <prompt> [options]

Options:
  --from-test            Include last test results in context
  --backup               Keep original file as .backup
```

**repl**
```bash
rl repl [options]

Options:
  --working-dir DIR      Directory for generated files (default: ./vibe_envs/)
```

---

## Dependencies

### Runtime
```
anthropic>=0.40.0    # Claude API
gymnasium>=0.29.0    # RL environment base
click>=8.0.0         # CLI framework (or typer)
rich>=13.0.0         # Pretty terminal output
```

### Development
```
pytest>=8.0.0
ruff>=0.1.0
```

### User's Environment
The tool assumes users have their domain-specific deps installed:
- Robotics: mujoco, pybullet, etc.
- Tool use: whatever tools they're simulating

---

## Development Plan

### Phase 1: Core Generation (Day 1-2)
- [ ] Project setup (pyproject.toml, structure)
- [ ] Basic CLI with `generate` command
- [ ] System prompt for tool use environments
- [ ] Claude API integration
- [ ] File output

### Phase 2: Testing (Day 2-3)
- [ ] `test` command implementation
- [ ] Sanity checks (import, reset, step)
- [ ] Random agent episode runner
- [ ] Results formatting

### Phase 3: Improvement Loop (Day 3-4)
- [ ] `improve` command
- [ ] Context building (current code + test results)
- [ ] Iterative refinement prompts

### Phase 4: Polish (Day 4-5)
- [ ] Interactive REPL mode
- [ ] Multiple environment templates (robotics, web)
- [ ] Error handling, edge cases
- [ ] Documentation

---

## Success Criteria

**For Personal Use**:
- Generates working environments for your robotics + tool use projects
- Saves time vs writing from scratch
- Improvement loop actually improves environments

**For Distribution** (later):
- Others can pip install and use
- Works across different use cases
- Clear documentation

---

## Future Considerations (Post-MVP)

If CLI proves valuable:

1. **Training Integration**
   - `rl train env.py --algo ppo --steps 50000`
   - Quick learnability check

2. **Web Version**
   - For demos, sharing, wider reach
   - Would require sandboxing (Docker/E2B)

3. **Environment Library**
   - Save/load tested environments
   - Share with others

4. **Agent Evaluation**
   - Test with actual LLM agents, not just random
   - Integration with your agent framework

---

## Comparison: Original PRD vs This PRD

| Aspect | Original (Web) | This (CLI) |
|--------|----------------|------------|
| Interface | React + Monaco | Terminal |
| Hosting | Vercel + Railway | None (local) |
| Sandbox | Docker required | Not needed |
| Complexity | High | Low |
| Time to build | 2 weeks | ~5 days |
| Testing | Remote sandbox | Local Python |
| Dependencies | Many | Few |
| Cost | $70/mo hosting | $0 + API costs |

---

## Open Questions

1. **Template detection**: Auto-detect env type from prompt, or require explicit flag?
2. **Test verbosity**: How much detail to show during test runs?
3. **State persistence**: Save session state between CLI invocations for REPL-like experience?
4. **Training check**: Include quick PPO training in test suite? (adds significant complexity)
