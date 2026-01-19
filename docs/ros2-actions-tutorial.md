# ROS2 Actions Tutorial

## What Are Actions?

Actions are for **long-running tasks** where you need:
- Progress updates (feedback)
- The ability to cancel
- A final result

> **Note:** Actions are less common in day-to-day robotics. Most robot control uses Topics (sensor streams) and Services (quick commands). Actions are mainly for **high-level planning** - navigation goals, mission execution, tasks that take seconds to minutes.

```
Client ──── goal ────────────────► Server
       ◄─── feedback ────────────  (working...)
       ◄─── feedback ────────────  (still working...)
       ◄─── result ──────────────  (done!)
```

---

## When to Use Actions vs Services

| | Service | Action |
|--|---------|--------|
| Duration | Fast (< 1 sec) | Long (seconds to minutes) |
| Feedback | None | Continuous updates |
| Cancellable | No | Yes |
| Blocking | Yes | No (async) |

**Examples:**
- "Add 5 + 3" → Service (instant)
- "Navigate to kitchen" → Action (takes time, want updates)
- "Pick up object" → Action (multi-step, might fail)

---

## The Food Delivery Analogy

```
┌─────────────────────────────────────────────────────────────┐
│                    FOOD DELIVERY APP                         │
│                                                              │
│   GOAL (your order):          FEEDBACK (tracking):          │
│   ┌─────────────────┐         ┌─────────────────┐           │
│   │ Pizza           │         │ Order received  │           │
│   │ 123 Main St     │         │ Being prepared  │           │
│   │                 │         │ Driver en route │           │
│   └─────────────────┘         │ 5 min away      │           │
│                               └─────────────────┘           │
│                                                              │
│   RESULT (completion):        CANCEL:                       │
│   ┌─────────────────┐         ┌─────────────────┐           │
│   │ Delivered!      │         │ Cancel order    │           │
│   │ Time: 25 min    │         │ (before arrival)│           │
│   └─────────────────┘         └─────────────────┘           │
└─────────────────────────────────────────────────────────────┘
```

| Food Delivery | ROS2 Action |
|---------------|-------------|
| Your order | **Goal** |
| Tracking updates | **Feedback** |
| "Delivered!" | **Result** |
| Cancel button | **Cancel** |

---

## Action Structure (Three Parts)

Unlike services (2 parts), actions have **3 parts**:

```
# ── GOAL ──
# What the client wants done
int32 target_position
---
# ── RESULT ──
# Final outcome when done
int32 final_position
bool success
---
# ── FEEDBACK ──
# Progress updates during execution
int32 current_position
float32 percent_complete
```

---

## Creating a New Package for Actions

```bash
cd ~/ros2_ws/src
ros2 pkg create action_tutorial --build-type ament_python --dependencies rclpy rclpy_action
```

---

## Using Built-in Action Types

For this tutorial, we'll use `Fibonacci` from `example_interfaces`:

```python
from example_interfaces.action import Fibonacci
```

Fibonacci action structure:
```
# Goal
int32 order        # "Calculate Fibonacci up to this number"
---
# Result
int32[] sequence   # The complete sequence [0, 1, 1, 2, 3, 5, 8...]
---
# Feedback
int32[] sequence  # Current progress [0, 1, 1, 2...]
```

---

## Action Server

### Key Imports

```python
from rclpy.action import ActionServer
from example_interfaces.action import Fibonacci
```

### Creating the Server

```python
self._action_server = ActionServer(
    self,                    # Node
    Fibonacci,               # Action type
    'fibonacci',             # Action name
    self.execute_callback    # Execution function
)
```

### The Execute Callback

This is where the work happens:

```python
def execute_callback(self, goal_handle):
    self.get_logger().info('Executing goal...')

    feedback_msg = Fibonacci.Feedback()
    feedback_msg.sequence = [0, 1]

    for i in range(1, goal_handle.request.order):
        # Check if cancelled
        if goal_handle.is_cancel_requested:
            goal_handle.canceled()
            return Fibonacci.Result()

        # Do work
        feedback_msg.sequence.append(
            feedback_msg.sequence[-1] + feedback_msg.sequence[-2]
        )

        # Send feedback
        goal_handle.publish_feedback(feedback_msg)
        time.sleep(1)  # Simulate slow work

    # Done - send result
    goal_handle.succeed()
    result = Fibonacci.Result()
    result.sequence = feedback_msg.sequence
    return result
```

### Key Points

| Method | What it does |
|--------|--------------|
| `goal_handle.publish_feedback(msg)` | Send progress update |
| `goal_handle.is_cancel_requested` | Check if client cancelled |
| `goal_handle.succeed()` | Mark as successful |
| `goal_handle.canceled()` | Mark as cancelled |
| `goal_handle.abort()` | Mark as failed |
| `return result` | Send final result |

---

## Action Client

### Key Imports

```python
from rclpy.action import ActionClient
from example_interfaces.action import Fibonacci
```

### Creating the Client

```python
self._action_client = ActionClient(self, Fibonacci, 'fibonacci')
```

### Sending a Goal

```python
def send_goal(self, order):
    goal_msg = Fibonacci.Goal()
    goal_msg.order = order

    self._action_client.wait_for_server()

    self._send_goal_future = self._action_client.send_goal_async(
        goal_msg,
        feedback_callback=self.feedback_callback
    )
    self._send_goal_future.add_done_callback(self.goal_response_callback)
```

### Handling Responses

```python
def goal_response_callback(self, future):
    goal_handle = future.result()
    if not goal_handle.accepted:
        self.get_logger().info('Goal rejected')
        return

    self.get_logger().info('Goal accepted')
    self._get_result_future = goal_handle.get_result_async()
    self._get_result_future.add_done_callback(self.get_result_callback)

def feedback_callback(self, feedback_msg):
    self.get_logger().info(f'Progress: {feedback_msg.feedback.sequence}')

def get_result_callback(self, future):
    result = future.result().result
    self.get_logger().info(f'Result: {result.sequence}')
```

---

## Complete Action Flow

```
CLIENT                                    SERVER
   │                                         │
   │  send_goal_async(order=5)               │
   │ ───────────────────────────────────────►│ execute_callback starts
   │                                         │
   │      goal_response (accepted)           │
   │◄─────────────────────────────────────── │
   │                                         │
   │      feedback [0, 1]                    │
   │◄─────────────────────────────────────── │ publish_feedback()
   │      feedback [0, 1, 1]                 │
   │◄─────────────────────────────────────── │
   │      feedback [0, 1, 1, 2]              │
   │◄─────────────────────────────────────── │
   │      feedback [0, 1, 1, 2, 3]           │
   │◄─────────────────────────────────────── │
   │                                         │
   │      result [0, 1, 1, 2, 3, 5]          │
   │◄─────────────────────────────────────── │ succeed() + return result
```

---

## Cancellation Flow

```
CLIENT                                    SERVER
   │                                         │
   │  send_goal_async(order=10)              │
   │ ───────────────────────────────────────►│ execute_callback starts
   │                                         │
   │      feedback [0, 1]                    │
   │◄─────────────────────────────────────── │
   │      feedback [0, 1, 1]                 │
   │◄─────────────────────────────────────── │
   │                                         │
   │  cancel_goal_async()                    │
   │ ───────────────────────────────────────►│ is_cancel_requested = True
   │                                         │
   │      result (canceled)                  │
   │◄─────────────────────────────────────── │ canceled() + return
```

---

## Registering in setup.py

```python
entry_points={
    'console_scripts': [
        'fibonacci_server = action_tutorial.fibonacci_server:main',
        'fibonacci_client = action_tutorial.fibonacci_client:main',
    ],
},
```

---

## Running Actions

### Terminal 1 - Start Server
```bash
source ~/ros2_ws/install/setup.bash
ros2 run action_tutorial fibonacci_server
```

### Terminal 2 - Run Client
```bash
source ~/ros2_ws/install/setup.bash
ros2 run action_tutorial fibonacci_client
```

### CLI Tools
```bash
# List actions
ros2 action list

# Get action info
ros2 action info /fibonacci

# Send goal from command line
ros2 action send_goal /fibonacci example_interfaces/action/Fibonacci "{order: 5}"

# Send goal with feedback
ros2 action send_goal /fibonacci example_interfaces/action/Fibonacci "{order: 5}" --feedback
```

---

## Action States

```
                    ┌──────────┐
                    │ ACCEPTED │
                    └────┬─────┘
                         │
           ┌─────────────┼─────────────┐
           │             │             │
           ▼             ▼             ▼
      ┌─────────┐  ┌──────────┐  ┌──────────┐
      │CANCELED │  │SUCCEEDED │  │ ABORTED  │
      └─────────┘  └──────────┘  └──────────┘
```

| State | When | Method |
|-------|------|--------|
| ACCEPTED | Server accepts the goal | (automatic) |
| SUCCEEDED | Task completed successfully | `goal_handle.succeed()` |
| CANCELED | Client cancelled, server acknowledged | `goal_handle.canceled()` |
| ABORTED | Task failed | `goal_handle.abort()` |

---

## Summary

| Component | Server | Client |
|-----------|--------|--------|
| Creates | `ActionServer()` | `ActionClient()` |
| Main function | `execute_callback()` | `send_goal_async()` |
| Sends feedback | `goal_handle.publish_feedback()` | Receives via callback |
| Completes | `goal_handle.succeed()` + return | Receives result via callback |
| Cancels | Check `is_cancel_requested` | `cancel_goal_async()` |

---

## Step-by-Step Code Walkthrough

### Server: goal_handle Explained

`goal_handle` is the control object passed to your callback:

| Property/Method | What it does |
|-----------------|--------------|
| `goal_handle.request` | The goal the client sent |
| `goal_handle.request.order` | Access specific goal fields |
| `goal_handle.publish_feedback(msg)` | Send progress updates |
| `goal_handle.is_cancel_requested` | Check if client cancelled |
| `goal_handle.succeed()` | Mark task as successful |
| `goal_handle.canceled()` | Mark task as canceled |
| `goal_handle.abort()` | Mark task as failed |

### Server: The Work Loop Pattern

```python
for i in range(1, goal_handle.request.order):
    # 1. Check for cancellation
    if goal_handle.is_cancel_requested:
        goal_handle.canceled()
        return Fibonacci.Result()

    # 2. Do one step of work
    next_num = feedback_msg.sequence[-1] + feedback_msg.sequence[-2]
    feedback_msg.sequence.append(next_num)

    # 3. Send progress update
    goal_handle.publish_feedback(feedback_msg)

    # 4. Simulate slow work
    time.sleep(1.0)

# 5. Complete the goal
goal_handle.succeed()
return result
```

### Client: The Callback Chain

Actions have **3 callbacks** that fire in sequence:

```
send_goal_async()
       │
       ▼
┌──────────────────────────┐
│ goal_response_callback() │ ← "Was my goal accepted?"
└──────────────────────────┘
       │
       ▼ (if accepted)
┌──────────────────────────┐
│ feedback_callback()      │ ← Called multiple times
│ feedback_callback()      │
│ feedback_callback()      │
└──────────────────────────┘
       │
       ▼
┌──────────────────────────┐
│ get_result_callback()    │ ← "Here's the final result"
└──────────────────────────┘
```

### Client: Why Two .result() Calls?

```python
# In goal_response_callback:
goal_handle = future.result()  # Get the goal handle

# In get_result_callback:
result = future.result().result  # .result() gets wrapper, .result gets data
```

### Client: Why Two Steps for Result?

```python
def goal_response_callback(self, future):
    goal_handle = future.result()           # Step 1: Get "order ticket"

    # Step 2: Request the result
    self._get_result_future = goal_handle.get_result_async()
    self._get_result_future.add_done_callback(self.get_result_callback)
```

The goal might be accepted but take a long time. Separating these allows you to do other things while waiting.

---

## Key Differences: Service vs Action

| | Service | Action |
|--|---------|--------|
| Callbacks | 1 (result) | 3 (response, feedback, result) |
| Server callback | `callback(request, response)` | `execute_callback(goal_handle)` |
| Return | `return response` | `goal_handle.succeed()` + `return result` |
| Feedback | Not possible | `publish_feedback()` |
| Cancel | Not possible | `is_cancel_requested` |
| Blocking | Yes (client waits) | No (async callbacks) |
