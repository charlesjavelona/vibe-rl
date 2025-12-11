"""Web automation environment prompt template."""

WEB_PROMPT = """
## Web Automation Environment Specifics

You are creating an environment for training/testing a web automation agent.

### Observation Space Design

Model the web page state:
```python
self.observation_space = spaces.Dict({
    "page_state": spaces.Discrete(num_pages),  # Which page we're on
    "form_filled": spaces.MultiBinary(num_fields),  # Which fields are filled
    "elements_visible": spaces.MultiBinary(num_elements),  # Visible elements
    "last_action_success": spaces.Discrete(2),  # Did last action work?
    "error_state": spaces.Discrete(num_error_types),  # Current error if any
})
```

Or flattened:
```python
obs_dim = num_pages + num_fields + num_elements + 2
self.observation_space = spaces.Box(low=0, high=1, shape=(obs_dim,), dtype=np.float32)
```

### Action Space Design

Web actions as discrete choices:
```python
# Simple discrete actions
self.action_space = spaces.Discrete(num_actions)

ACTIONS = {
    0: "click_search",
    1: "click_submit",
    2: "fill_username",
    3: "fill_password",
    4: "select_dropdown",
    5: "scroll_down",
    6: "go_back",
    # etc.
}
```

Or structured with targets:
```python
self.action_space = spaces.Dict({
    "action_type": spaces.Discrete(num_action_types),  # click, fill, select
    "target_element": spaces.Discrete(num_elements),
    "input_value": spaces.Discrete(num_input_options),  # For fill actions
})
```

### Page State Machine

Model the website as pages with transitions:
```python
PAGES = {
    0: "home",
    1: "search_results",
    2: "product_detail",
    3: "cart",
    4: "checkout",
    5: "confirmation",  # Success terminal
    6: "error",         # Failure terminal
}

TRANSITIONS = {
    ("home", "click_search"): "search_results",
    ("search_results", "click_product"): "product_detail",
    ("product_detail", "click_add_cart"): "cart",
    # etc.
}
```

### Reward Structure

```python
# Per-step rewards
reward = -0.1  # Small step penalty (encourages efficiency)

# Progress rewards
if new_page in progress_pages:
    reward += 5  # Forward progress

# Action validity
if not action_valid:
    reward -= 5  # Invalid action penalty

# Terminal rewards
if page == "confirmation":
    reward += 100  # Task complete
elif page == "error":
    reward -= 50  # Failed
```

### Simulating Web Behavior

```python
def _execute_action(self, action):
    action_name = ACTIONS[action]
    current_page = self._current_page

    # Check if action is valid on current page
    if action_name not in VALID_ACTIONS[current_page]:
        return False, "invalid_action"

    # Simulate action effect
    if action_name.startswith("fill_"):
        field = action_name.replace("fill_", "")
        self._filled_fields.add(field)
        return True, None

    elif action_name.startswith("click_"):
        # Check transition
        key = (current_page, action_name)
        if key in TRANSITIONS:
            self._current_page = TRANSITIONS[key]
            return True, None
        return False, "no_transition"

    return True, None
```

### Common Scenarios

- E-commerce checkout flow
- Form filling (login, registration, applications)
- Search and select (find product, select options)
- Multi-step wizards
- Navigation tasks

### Stochasticity (Optional)

Add realistic web behavior:
```python
# Random page load delays (simulated)
# Occasional action failures
if self.np_random.random() < 0.05:
    return False, "timeout"

# A/B test variations
# Session state changes
```

Note: This environment simulates web interactions. For real web automation testing, you'd use Selenium, Playwright, or similar."""
