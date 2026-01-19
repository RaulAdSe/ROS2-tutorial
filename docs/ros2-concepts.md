# ROS2 Communication Concepts

## The Three Patterns

ROS2 has three ways for nodes to communicate:

| Pattern | Use Case | Analogy | How Common |
|---------|----------|---------|------------|
| **Topics** | Continuous data streams | Radio broadcast | ⭐⭐⭐ Very common |
| **Services** | Quick request/response | Shop counter | ⭐⭐ Common |
| **Actions** | Long tasks with feedback | Food delivery app | ⭐ Rare (high-level only) |

**In practice:** 90% of robotics uses Topics and Services. Actions are for mission planning, navigation goals, and tasks that take seconds to minutes.

---

## Topics (Pub/Sub)

**One-way, continuous, fire-and-forget.**

```
Publisher ──── message ────► Topic ────► Subscriber
               message ────►       ────► Subscriber
               message ────►       ────► Subscriber
               (forever...)
```

- Publisher doesn't know/care if anyone is listening
- Messages keep flowing
- No response expected

**Use for:** Sensor data, camera frames, robot position, continuous streams.

---

## Services (Request/Response)

**Two-way, one-shot, blocking.**

```
Client ──── request ────► Server
       ◄─── response ────
       (done)
```

- Client waits for response
- Single exchange, then done
- Synchronous (blocks until complete)

**Use for:** Quick commands, queries, calculations.

### Your Insight: Services as Temporary Topics

You're right to notice the connection. Under the hood, a service is roughly:

```
SERVICE CALL (conceptually):

1. Client creates temporary "response" topic
2. Client sends request + "reply to this topic"
3. Server processes, publishes response to that topic
4. Client receives response
5. Temporary topic destroyed
```

```
┌────────┐  request + reply_address   ┌────────┐
│ Client │ ──────────────────────────►│ Server │
│        │                            │        │
│        │◄────────────────────────── │        │
└────────┘  response (to that address)└────────┘
```

**Key difference from topics:**
- Topics: permanent channels, many messages
- Services: temporary exchange, one request → one response

---

## Actions (Goal/Feedback/Result)

**For long-running tasks with progress updates and cancellation.**

> **Note:** Actions are less common in day-to-day robotics. Most robot control uses **Topics** (sensor streams, motor commands) and **Services** (quick queries, config changes). Actions are mainly for **high-level planning** - things like "navigate to room X" or "execute mission plan" that take minutes, not milliseconds. If your task completes in under a second, use a Service instead.

```
Client ──── goal ────────────────► Server
       ◄─── feedback ────────────  (working...)
       ◄─── feedback ────────────  (still working...)
       ◄─── feedback ────────────  (almost done...)
       ◄─── result ──────────────  (done!)
```

### The Food Delivery Analogy

| Stage | Food Delivery | ROS2 Action |
|-------|---------------|-------------|
| Order | "Deliver pizza to 123 Main St" | **Goal** - what you want done |
| Updates | "Driver picked up order" | **Feedback** - progress updates |
| | "Driver 5 min away" | |
| | "Driver arrived" | |
| Completion | "Delivered! Here's receipt" | **Result** - final outcome |
| Cancel | "Cancel my order" | **Cancel** - abort the task |

### When to Use Actions vs Services

| | Service | Action |
|--|---------|--------|
| Duration | Fast (< 1 sec) | Long (seconds to minutes) |
| Feedback | None | Continuous updates |
| Cancellable | No | Yes |
| Blocking | Yes (client waits) | No (client can do other things) |

**Examples:**

| Task | Pattern | Why |
|------|---------|-----|
| "Add 5 + 3" | Service | Instant, no progress needed |
| "Get battery level" | Service | Quick query |
| "Navigate to kitchen" | Action | Takes time, want progress, might cancel |
| "Pick up object" | Action | Multi-step, could fail mid-way |
| "Record 30 sec video" | Action | Long task, want to know progress |

### Action Structure

An action has THREE parts (vs service's two):

```
# Goal (what client wants)
int32 target_position
---
# Result (final outcome)
int32 final_position
bool success
---
# Feedback (progress updates)
int32 current_position
float32 percent_complete
```

### Action Flow

```
CLIENT                                    SERVER
   │                                         │
   │  1. send_goal(target=100)               │
   │ ───────────────────────────────────────►│
   │                                         │ 2. accept goal, start working
   │                                         │
   │      feedback(current=20, 20%)          │
   │◄─────────────────────────────────────── │ 3. periodic updates
   │      feedback(current=50, 50%)          │
   │◄─────────────────────────────────────── │
   │      feedback(current=80, 80%)          │
   │◄─────────────────────────────────────── │
   │                                         │
   │      result(final=100, success=True)    │
   │◄─────────────────────────────────────── │ 4. task complete
   │                                         │
```

### Cancellation

```
CLIENT                                    SERVER
   │                                         │
   │  send_goal(target=100)                  │
   │ ───────────────────────────────────────►│
   │                                         │ (working...)
   │      feedback(current=30, 30%)          │
   │◄─────────────────────────────────────── │
   │                                         │
   │  cancel_goal()                          │
   │ ───────────────────────────────────────►│
   │                                         │ (stops work)
   │      result(canceled=True)              │
   │◄─────────────────────────────────────── │
```

---

## Comparison Summary

```
TOPICS          SERVICES         ACTIONS
──────          ────────         ───────
  │               │  │             │
  │               │  │             │  ◄── goal
  ▼               ▼  │             │
  │               │  │             ▼  ◄── feedback
  ▼               ▼  │             │
  │               │  │             ▼  ◄── feedback
  ▼                  │             │
  │                  ▼             ▼  ◄── result
  ▼
(continuous)    (one-shot)    (long task)
```

| | Topics | Services | Actions |
|--|--------|----------|---------|
| Direction | One-way | Two-way | Two-way |
| Duration | Continuous | Instant | Long-running |
| Feedback | No | No | Yes |
| Cancellable | N/A | No | Yes |
| Response | No | Yes (one) | Yes (result + feedback) |
| Blocking | No | Yes | No |

---

## Real Robot Example

Imagine a robot that needs to:
1. Stream camera images
2. Check battery level
3. Navigate to a location

```
┌─────────────────────────────────────────────────────────┐
│                      ROBOT                               │
│                                                          │
│  ┌──────────┐                                           │
│  │  Camera  │ ─── /camera/image (Topic) ───► continuous │
│  └──────────┘                                           │
│                                                          │
│  ┌──────────┐                                           │
│  │ Battery  │ ─── /get_battery (Service) ──► quick ask  │
│  └──────────┘                                           │
│                                                          │
│  ┌──────────┐                                           │
│  │   Nav    │ ─── /navigate (Action) ──────► long task  │
│  └──────────┘     with feedback & cancel                │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## Advanced: Handling Fast Data Streams (Tutorial 4 Preview)

### The Problem

Real robots have fast sensors. What happens when processing is slower than incoming data?

```
Camera (30 fps)                    Processor
     │                                │
     │──► frame 1 ──────────────────► │ callback starts (takes 100ms)
     │──► frame 2 ──────────────────► │ ??? blocked? queued? dropped?
     │──► frame 3 ──────────────────► │
     │──► frame 4 ──────────────────► │ callback still processing frame 1...
     │──► frame 5 ──────────────────► │
```

### Concepts to Learn

| Concept | What it solves |
|---------|----------------|
| **QoS (Quality of Service)** | Keep latest only? Queue all? Reliable delivery? |
| **Callback Groups** | Run callbacks in parallel or sequential |
| **Executors** | Single-threaded vs multi-threaded processing |
| **Race Conditions** | Two callbacks accessing same data simultaneously |
| **Buffer/Queue Size** | How many messages to hold before dropping |

### QoS Policies Preview

```python
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy

# "Give me ALL frames, queue them up"
reliable_qos = QoSProfile(
    reliability=QoSReliabilityPolicy.RELIABLE,
    history=QoSHistoryPolicy.KEEP_ALL
)

# "Just give me the latest, drop old ones"
sensor_qos = QoSProfile(
    reliability=QoSReliabilityPolicy.BEST_EFFORT,
    history=QoSHistoryPolicy.KEEP_LAST,
    depth=1  # only keep 1 message
)
```

### Executors Preview

```python
# Single-threaded (default) - callbacks run one at a time
rclpy.spin(node)

# Multi-threaded - callbacks can run in parallel
from rclpy.executors import MultiThreadedExecutor
executor = MultiThreadedExecutor()
executor.add_node(node)
executor.spin()
```

### Callback Groups Preview

```python
from rclpy.callback_groups import ReentrantCallbackGroup, MutuallyExclusiveCallbackGroup

# Can run multiple instances simultaneously
parallel_group = ReentrantCallbackGroup()

# Only one at a time (prevents race conditions)
serial_group = MutuallyExclusiveCallbackGroup()

self.subscription = self.create_subscription(
    Image, 'camera', self.callback, 10,
    callback_group=parallel_group  # Allow parallel processing
)
```

### When You Need This

| Scenario | Solution |
|----------|----------|
| Processing slower than sensor rate | Keep latest only (QoS depth=1) |
| Can't lose any messages | RELIABLE + KEEP_ALL |
| Heavy processing per message | MultiThreadedExecutor |
| Shared state between callbacks | MutuallyExclusiveCallbackGroup or locks |
| Real-time requirements | Tune QoS + executor carefully |

---

## Next Steps

- **Tutorial 1:** Topics (Publisher) ✅
- **Tutorial 2:** Services (Server/Client) ✅
- **Tutorial 3:** Actions (Goal/Feedback/Result)
- **Tutorial 4:** Fast Data Streams (QoS, Executors, Callback Groups)
