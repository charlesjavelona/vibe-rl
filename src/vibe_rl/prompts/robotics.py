"""Robotics environment prompt template."""

ROBOTICS_PROMPT = """
## Robotics Environment Specifics

You are creating an environment for training/testing a robot control policy.

### Observation Space Design

Typically continuous (Box) with:
- Joint positions (angles)
- Joint velocities
- End-effector position/orientation
- Sensor readings (force, contact, distance)
- Goal position/state

Example:
```python
obs_dim = num_joints * 2 + end_effector_dim + goal_dim
self.observation_space = spaces.Box(
    low=-np.inf,
    high=np.inf,
    shape=(obs_dim,),
    dtype=np.float32
)
```

Or structured:
```python
self.observation_space = spaces.Dict({
    "joint_pos": spaces.Box(low=-np.pi, high=np.pi, shape=(num_joints,)),
    "joint_vel": spaces.Box(low=-10, high=10, shape=(num_joints,)),
    "ee_pos": spaces.Box(low=-2, high=2, shape=(3,)),
    "goal": spaces.Box(low=-2, high=2, shape=(3,)),
})
```

### Action Space Design

Usually continuous (Box) for:
- Joint torques
- Joint velocity targets
- End-effector velocity/position delta

```python
# Torque control
self.action_space = spaces.Box(
    low=-1.0,
    high=1.0,
    shape=(num_joints,),
    dtype=np.float32
)
```

Or discrete for action primitives:
```python
# Discrete primitives
self.action_space = spaces.Discrete(num_primitives)
# 0: move_left, 1: move_right, 2: grasp, 3: release, etc.
```

### Reward Structure

Dense rewards (easier to learn):
```python
distance_to_goal = np.linalg.norm(ee_pos - goal_pos)
reward = -distance_to_goal  # Negative distance
reward -= 0.01 * np.sum(action**2)  # Energy penalty
if distance_to_goal < threshold:
    reward += 100  # Success bonus
```

Sparse rewards (harder but cleaner):
```python
reward = 100 if success else 0
reward -= 0.01  # Small step penalty
```

### Physics Simulation (Simplified)

Without a real physics engine, simulate basic dynamics:
```python
def step(self, action):
    # Simple velocity integration
    self._joint_vel += action * self.dt * self.action_scale
    self._joint_vel = np.clip(self._joint_vel, -self.max_vel, self.max_vel)
    self._joint_pos += self._joint_vel * self.dt
    self._joint_pos = np.clip(self._joint_pos, self.joint_limits[0], self.joint_limits[1])

    # Update end-effector (simplified forward kinematics)
    self._ee_pos = self._compute_ee_pos(self._joint_pos)
```

### Common Tasks

- Reaching: Move end-effector to target position
- Pushing: Push object to target location
- Pick-and-place: Grasp object, move, release
- Insertion: Precise alignment and insertion
- Following: Track a moving target

### Termination Conditions

```python
terminated = (
    distance_to_goal < success_threshold or  # Success
    self._step_count >= self.max_steps or    # Timeout (use truncated)
    self._check_collision() or               # Collision
    np.any(np.abs(self._joint_pos) > self.joint_limits)  # Joint limits
)
```

Note: For real robotics training, you'd use MuJoCo, PyBullet, or Isaac Gym. This environment is for prototyping the reward structure and state representation."""
