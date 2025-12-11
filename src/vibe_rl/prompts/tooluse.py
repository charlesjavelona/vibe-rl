"""Tool use environment prompt template."""

TOOLUSE_PROMPT = """
## Tool Use Environment Specifics

You are creating an environment for training/testing an agent that selects and executes tools.

### Observation Space Design

Use a Dict space with:
- `current_state`: Discrete or Box representing task progress
- `last_tool_result`: Box or Text encoding of last tool's output
- `available_tools`: MultiDiscrete or mask indicating which tools are valid
- `task_context`: Box encoding of the task description/goal

Example:
```python
self.observation_space = spaces.Dict({
    "state": spaces.Discrete(num_states),
    "last_result": spaces.Box(low=-1, high=1, shape=(result_dim,), dtype=np.float32),
    "tool_mask": spaces.MultiBinary(num_tools),
    "context": spaces.Box(low=0, high=1, shape=(context_dim,), dtype=np.float32),
})
```

### Action Space Design

Use Discrete for tool selection, or Dict if tools have arguments:
```python
# Simple: just pick a tool
self.action_space = spaces.Discrete(num_tools)

# With arguments
self.action_space = spaces.Dict({
    "tool": spaces.Discrete(num_tools),
    "args": spaces.Box(low=0, high=1, shape=(max_args,), dtype=np.float32),
})
```

### Reward Structure

- `+large (e.g., +100)`: Task completed successfully
- `+small (e.g., +1-10)`: Intermediate progress (correct tool used)
- `-1 per step`: Encourages efficiency
- `-medium (e.g., -10)`: Invalid tool call or wrong tool
- `-large (e.g., -50)`: Unrecoverable error

### State Machine

Model the task as states with transitions:
```python
STATES = {
    0: "initial",
    1: "searched",
    2: "selected",
    3: "confirmed",
    4: "completed",  # terminal success
    5: "failed",     # terminal failure
}
```

### Tool Simulation

Simulate tool behavior deterministically or with noise:
```python
def _execute_tool(self, tool_id, args=None):
    if tool_id == SEARCH_TOOL:
        # Simulate search results
        return {"results": [...], "success": True}
    elif tool_id == SELECT_TOOL:
        # Simulate selection
        return {"selected": args[0], "success": True}
    # etc.
```

### Example Tools

Common tool use scenarios:
- Search/lookup tools (API calls, database queries)
- Selection/filtering tools (pick from results)
- Action tools (book, purchase, submit)
- Confirmation tools (verify, review)

Remember: The environment SIMULATES tool behavior. It doesn't call real APIs."""
