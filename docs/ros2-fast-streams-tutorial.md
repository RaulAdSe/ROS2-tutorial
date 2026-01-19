# ROS2 Fast Data Streams Tutorial

## The Most Important Concept: Async World, Sync Callback

**ROS2 is inherently asynchronous.** Messages arrive whenever, callbacks fire unpredictably. We don't fight this.

**But INSIDE each callback, we can be synchronous.** That's our choice.

```
┌─────────────────────────────────────────────────────────────────┐
│                     THE ASYNC PART (ROS2)                       │
│                                                                 │
│   Messages arrive WHENEVER:                                     │
│                                                                 │
│   sensor ──► msg ──► msg ──► msg ──► msg ──►                   │
│              ↓       ↓       ↓       ↓                         │
│           callback callback callback callback                   │
│           triggered triggered triggered triggered               │
│                                                                 │
│   We DON'T control WHEN callbacks fire.                        │
│   That's async. That's ROS2. We accept it.                     │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                     THE SYNC PART (Our approach)                │
│                                                                 │
│   INSIDE each callback, we process synchronously:              │
│                                                                 │
│   callback fires ──► step1 ──► step2 ──► step3 ──► done        │
│                      (wait)    (wait)    (wait)                │
│                                                                 │
│   We DO control WHAT HAPPENS inside the callback.              │
│   That's sync. That's our choice.                              │
└─────────────────────────────────────────────────────────────────┘
```

### The Difference

| Aspect | Async (ROS2 default) | Our Sync Approach |
|--------|---------------------|-------------------|
| **When callback fires** | Async (we don't control) | Async (same) |
| **What happens inside** | Often async too (call_async, futures) | Synchronous (blocking) |
| **Logic location** | Scattered across callbacks | One place |
| **Reading the code** | Jump around | Top to bottom |

### The Key Insight

> **We're not making ROS2 synchronous.**
> We're making **our processing logic** synchronous **within** ROS2's async framework.

```
ROS2 async event loop:
    ↓
    callback triggered (async - we don't control when)
    ↓
    ┌─────────────────────────────────┐
    │  OUR CODE (sync - we control)   │
    │                                 │
    │  step1 → step2 → step3 → done   │
    │                                 │
    └─────────────────────────────────┘
    ↓
    callback returns
    ↓
    back to async event loop...
```

**The world is async. Our callback is sync.** That's the pattern.

---

## The Core Philosophy: Everything in ONE Callback

In ROS2, the **default tutorial approach** chains data through multiple nodes asynchronously:

```
Node A publishes → Node B callback → Node B publishes → Node C callback → ...
```

This creates **"callback hell"** - your logic is scattered across many callbacks, making it hard to:
- Read and understand the flow
- Debug issues
- Reason about timing and data dependencies

**This tutorial takes a different approach:** Force EVERYTHING into a **single callback**.

```
┌────────────────────────────────────────────────────────────┐
│                    ONE CALLBACK                            │
│                                                            │
│   receive ──► stage_1() ──► stage_2() ──► stage_3() ──► publish   │
│                                                            │
│   All processing happens HERE, synchronously, in order.    │
└────────────────────────────────────────────────────────────┘
```

### Why Force Synchronous?

| Async (typical ROS2) | Sync (our approach) |
|---------------------|---------------------|
| Logic spread across files/callbacks | All logic in one place |
| Hard to trace data flow | Read top-to-bottom like normal code |
| Race conditions possible | No race conditions |
| "When does X happen?" - unclear | "When does X happen?" - obvious |
| Harder to debug | Print statements work naturally |

### The Trade-off

Synchronous means **blocking**. If stage_2() takes 100ms, everything waits.

But that's often fine! And when it's not, you'll know exactly WHERE the bottleneck is because your code is readable.

---

## The Problem This Tutorial Solves

Real robots have fast sensors. What happens when processing is slower than data arrival?

```
Camera (30 fps = 33ms per frame)

Frame 1 ──► callback starts (takes 100ms to process)
Frame 2 ──► ???
Frame 3 ──► ???
Frame 4 ──► callback still processing frame 1...
Frame 5 ──► ???
```

**Questions:**
- Are frames 2-5 queued? Dropped? Blocking?
- What if we need ALL frames?
- What if we only care about the LATEST frame?
- Can we process frames in parallel?

---

## Key Concepts

| Concept | What it controls |
|---------|------------------|
| **QoS (Quality of Service)** | Message delivery guarantees & buffering |
| **Executors** | How callbacks are scheduled (threads) |
| **Callback Groups** | Which callbacks can run in parallel |

---

## QoS (Quality of Service)

QoS is a set of policies that control how messages are delivered.

### The Main Policies

| Policy | Options | What it means |
|--------|---------|---------------|
| **Reliability** | RELIABLE / BEST_EFFORT | Guarantee delivery or not |
| **History** | KEEP_LAST / KEEP_ALL | Keep N messages or all |
| **Depth** | 1, 10, 100... | Queue size (with KEEP_LAST) |
| **Durability** | VOLATILE / TRANSIENT_LOCAL | Save messages for late subscribers |

### Common QoS Profiles

```python
from rclpy.qos import qos_profile_sensor_data, qos_profile_system_default

# Sensor data: fast, may drop
qos_profile_sensor_data
# - BEST_EFFORT (may lose messages)
# - KEEP_LAST, depth=5
# - Good for: cameras, lidar, high-frequency sensors

# System default: reliable
qos_profile_system_default
# - RELIABLE (guaranteed delivery)
# - KEEP_LAST, depth=10
# - Good for: commands, configuration
```

### Custom QoS

```python
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

# "Only keep the latest frame, drop old ones"
latest_only = QoSProfile(
    reliability=ReliabilityPolicy.BEST_EFFORT,
    history=HistoryPolicy.KEEP_LAST,
    depth=1
)

# "Keep all messages, guarantee delivery"
keep_all = QoSProfile(
    reliability=ReliabilityPolicy.RELIABLE,
    history=HistoryPolicy.KEEP_ALL
)

# Using custom QoS
self.subscription = self.create_subscription(
    Image,
    'camera/image',
    self.callback,
    latest_only  # Pass QoS profile instead of int
)
```

### QoS Decision Guide

| Scenario | Reliability | History | Depth |
|----------|-------------|---------|-------|
| Camera stream (process latest) | BEST_EFFORT | KEEP_LAST | 1 |
| Sensor data (some loss OK) | BEST_EFFORT | KEEP_LAST | 5 |
| Commands (can't lose) | RELIABLE | KEEP_LAST | 10 |
| Logging (keep everything) | RELIABLE | KEEP_ALL | - |

---

## Executors

Executors control **how callbacks are scheduled**.

### Single-Threaded (Default)

```python
# Default behavior
rclpy.spin(node)
```

```
Callback 1 ─────────────►│
                         │ (blocked)
Callback 2               │─────────────►│
                                        │ (blocked)
Callback 3                              │─────────────►
```

**One callback at a time.** If callback 1 takes 100ms, callbacks 2 and 3 wait.

### Multi-Threaded Executor

```python
from rclpy.executors import MultiThreadedExecutor

executor = MultiThreadedExecutor(num_threads=4)
executor.add_node(node)
executor.spin()
```

```
Callback 1 ─────────────►
Callback 2 ─────────────►  (parallel!)
Callback 3 ─────────────►
Callback 4 ─────────────►
```

**Callbacks can run in parallel.** But beware of race conditions!

### Executor Comparison

| | SingleThreadedExecutor | MultiThreadedExecutor |
|--|------------------------|----------------------|
| Parallelism | None | Yes |
| Thread safety | Automatic | You must handle |
| Performance | Lower | Higher |
| Complexity | Simple | More complex |
| Use when | Callbacks are fast | Callbacks are slow |

---

## Callback Groups

Callback groups control **which callbacks can run together**.

### Two Types

```python
from rclpy.callback_groups import ReentrantCallbackGroup, MutuallyExclusiveCallbackGroup
```

| Type | Behavior |
|------|----------|
| `ReentrantCallbackGroup` | Multiple callbacks can run simultaneously |
| `MutuallyExclusiveCallbackGroup` | Only one callback at a time (safe) |

### Default Behavior

By default, all callbacks are in a `MutuallyExclusiveCallbackGroup` - they don't run in parallel even with `MultiThreadedExecutor`.

### The Restaurant Analogy

Understanding callback groups is easier with an analogy:

```
SINGLE-THREADED (default) = One waiter

    Customer orders → Waiter goes to kitchen → Waiter WAITS for food
                                                        ↓
                                    Problem: Who takes new orders? Nobody!
                                    The waiter is stuck waiting. DEADLOCK.


MULTI-THREADED + ONE CALLBACK GROUP = Multiple waiters, same job

    Waiter 1 goes to kitchen, waits...
    Waiter 2 wants to bring food back, but...
        → "Sorry, Waiter 1 from your group is busy, you must wait"

    Still deadlock! They're blocking each other.


MULTI-THREADED + SEPARATE CALLBACK GROUPS = Waiters with different jobs

    Waiter 1 (sub_group):    Takes orders from tables
    Waiter 2 (client_group): Brings food from kitchen

    Waiter 1 sends order to kitchen, waits...
    Waiter 2 can STILL bring the food back!
        → No deadlock. Different jobs, don't block each other.
```

**In code:**
```python
# TWO callback groups = separate jobs
self.sub_group = MutuallyExclusiveCallbackGroup()     # Table duty
self.client_group = MutuallyExclusiveCallbackGroup()  # Kitchen duty

self.subscription = ..., callback_group=self.sub_group      # Waiter 1
self.client = ..., callback_group=self.client_group         # Waiter 2
```

### Enabling Parallel Callbacks

```python
from rclpy.callback_groups import ReentrantCallbackGroup

class MyNode(Node):
    def __init__(self):
        super().__init__('my_node')

        # Create a reentrant group (allows parallel)
        self.parallel_group = ReentrantCallbackGroup()

        # Assign subscription to the group
        self.sub = self.create_subscription(
            Image,
            'camera',
            self.image_callback,
            10,
            callback_group=self.parallel_group
        )
```

### Protecting Shared Data

If callbacks share data, you need protection:

```python
import threading

class MyNode(Node):
    def __init__(self):
        super().__init__('my_node')
        self.lock = threading.Lock()
        self.shared_data = []

        self.parallel_group = ReentrantCallbackGroup()
        self.sub = self.create_subscription(
            Image, 'camera', self.callback, 10,
            callback_group=self.parallel_group
        )

    def callback(self, msg):
        # Process image (can happen in parallel)
        result = self.process_image(msg)

        # Protect shared data access
        with self.lock:
            self.shared_data.append(result)
```

---

## Race Conditions

### The Problem

```
Thread 1: read counter (= 5)
Thread 2: read counter (= 5)
Thread 1: counter = 5 + 1 = 6
Thread 2: counter = 5 + 1 = 6  # Wrong! Should be 7
```

### Solutions

**1. Use MutuallyExclusiveCallbackGroup (no parallelism)**
```python
safe_group = MutuallyExclusiveCallbackGroup()
```

**2. Use locks for shared data**
```python
self.lock = threading.Lock()

def callback(self, msg):
    with self.lock:
        self.counter += 1
```

**3. Use thread-safe data structures**
```python
from queue import Queue
self.results = Queue()  # Thread-safe

def callback(self, msg):
    result = process(msg)
    self.results.put(result)  # Thread-safe
```

---

## Complete Example: Fast Camera Processing

```python
#!/usr/bin/env python3
import threading
import time
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import Image


class FastCameraProcessor(Node):
    def __init__(self):
        super().__init__('fast_camera_processor')

        # QoS: only keep latest frame
        camera_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )

        # Callback group: allow parallel processing
        self.processing_group = ReentrantCallbackGroup()

        # Thread-safe counter
        self.lock = threading.Lock()
        self.frames_processed = 0

        # Subscription with QoS and callback group
        self.subscription = self.create_subscription(
            Image,
            'camera/image_raw',
            self.image_callback,
            camera_qos,
            callback_group=self.processing_group
        )

        self.get_logger().info('Fast camera processor ready')

    def image_callback(self, msg):
        start = time.time()

        # Simulate heavy processing (100ms)
        self.process_image(msg)

        # Thread-safe counter update
        with self.lock:
            self.frames_processed += 1
            count = self.frames_processed

        elapsed = time.time() - start
        self.get_logger().info(
            f'Processed frame {count} in {elapsed:.3f}s'
        )

    def process_image(self, msg):
        # Simulate heavy processing
        time.sleep(0.1)


def main(args=None):
    rclpy.init(args=args)
    node = FastCameraProcessor()

    # Use multi-threaded executor for parallel callbacks
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)

    try:
        executor.spin()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
```

---

## Pattern: Producer-Consumer with Queue

When processing can't keep up, use a queue:

```python
import threading
from queue import Queue

class QueuedProcessor(Node):
    def __init__(self):
        super().__init__('queued_processor')

        self.frame_queue = Queue(maxsize=10)

        # Fast callback just queues frames
        self.sub = self.create_subscription(
            Image, 'camera', self.fast_callback, 10
        )

        # Separate thread for slow processing
        self.worker = threading.Thread(target=self.process_loop)
        self.worker.start()

    def fast_callback(self, msg):
        # Non-blocking: just queue the frame
        try:
            self.frame_queue.put_nowait(msg)
        except:
            self.get_logger().warn('Queue full, dropping frame')

    def process_loop(self):
        while rclpy.ok():
            msg = self.frame_queue.get()  # Blocks until frame available
            self.slow_process(msg)

    def slow_process(self, msg):
        # Heavy processing here
        time.sleep(0.1)
```

---

## Configuration Cheat Sheet

| Problem | Solution |
|---------|----------|
| Processing slower than sensor | QoS: KEEP_LAST, depth=1 |
| Need all messages | QoS: RELIABLE + KEEP_ALL |
| Callbacks blocking each other | MultiThreadedExecutor |
| Need parallel callbacks | ReentrantCallbackGroup |
| Shared data corruption | threading.Lock or Queue |
| Memory growing unbounded | Limit queue depth |

---

## Debugging Tips

### Check QoS compatibility
```bash
ros2 topic info /camera/image --verbose
```

### Monitor callback timing
```python
import time

def callback(self, msg):
    start = time.time()
    # ... process ...
    self.get_logger().info(f'Callback took {time.time() - start:.3f}s')
```

### Check message rates
```bash
ros2 topic hz /camera/image
ros2 topic bw /camera/image  # bandwidth
```

---

## Summary

| Component | Default | For Fast Streams |
|-----------|---------|------------------|
| QoS | RELIABLE, KEEP_LAST(10) | BEST_EFFORT, KEEP_LAST(1) |
| Executor | SingleThreaded | MultiThreaded |
| Callback Group | MutuallyExclusive | Reentrant |
| Shared Data | Unsafe | Use locks/queues |

---

## Hands-On Exercises

We'll build a complete synchronous pipeline, step by step:

### Exercise 1: See the Problem
Build a fast publisher + slow subscriber. Watch messages pile up.
**Learn:** Why we need to control message flow.

### Exercise 2: QoS - Only Keep Latest
Use QoS to drop old messages, keep only the freshest data.
**Learn:** `KEEP_LAST(1)` - the key to real-time processing.

### Exercise 3: Single-Callback Pipeline
Build a multi-stage pipeline INSIDE ONE callback:
```
receive → validate → transform → filter → publish
```
**Learn:** The core pattern - all logic in one place.

### Exercise 4: Sync Service Calls in Pipeline
Call a service and WAIT for the result, all inside your callback.
**Learn:** `call()` vs `call_async()` - forcing synchronous behavior.

### Exercise 5: Complete Example
Build a "sensor fusion" node that:
- Receives sensor data (subscriber)
- Validates it (sync function)
- Calls a processing service (sync call)
- Publishes result (publisher)
All in ONE callback, readable top-to-bottom.

---

## Key Insight

> **One callback. Synchronous. Readable.**
>
> ROS2 gives you tools for async parallelism (MultiThreadedExecutor, ReentrantCallbackGroup).
> Ignore them until you PROVE you need them.
>
> Your first instinct should be: "Can I do this in one callback?"

---

## Implementation: Synchronous Pipeline Demo

We built a fully synchronous system with 3 nodes. Here's the architecture:

```
┌─────────────────┐    'numbers'     ┌─────────────────┐    'processed'
│  fast_publisher │ ───────────────► │  sync_pipeline  │ ───────────────►
│    (10 Hz)      │     (topic)      │                 │      (topic)
└─────────────────┘                  └────────┬────────┘
                                              │
                                              │ 'doubler' (service call)
                                              ▼
                                     ┌─────────────────┐
                                     │ doubler_service │
                                     │   (Kitchen)     │
                                     │  One request    │
                                     │  at a time      │
                                     └─────────────────┘
```

### Inside sync_pipeline (The Key Part)

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         SYNC_PIPELINE NODE                                │
│                                                                          │
│   ┌─────────────────┐              ┌─────────────────┐                   │
│   │   sub_group     │              │  client_group   │                   │
│   │   (Waiter 1)    │              │   (Waiter 2)    │                   │
│   │                 │              │                 │                   │
│   │  subscription   │              │  service client │                   │
│   └────────┬────────┘              └────────┬────────┘                   │
│            │                                │                            │
│            ▼                                ▼                            │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                     pipeline_callback()                          │   │
│   │                                                                  │   │
│   │   1. RECEIVE number                                              │   │
│   │          │                                                       │   │
│   │          ▼                                                       │   │
│   │   2. CALL SERVICE ──────► doubler_service ──────► response      │   │
│   │          │                   (Waiter 2                │          │   │
│   │          │ (Waiter 1         handles this)            │          │   │
│   │          │  waits here)                               │          │   │
│   │          ◄────────────────────────────────────────────┘          │   │
│   │          │                                                       │   │
│   │          ▼                                                       │   │
│   │   3. GOT RESPONSE                                                │   │
│   │          │                                                       │   │
│   │          ▼                                                       │   │
│   │   4. PUBLISH result                                              │   │
│   │                                                                  │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

### The Code Pattern

```python
class SyncPipeline(Node):
    def __init__(self):
        super().__init__('sync_pipeline')

        # CRITICAL: Two separate callback groups
        self.sub_group = MutuallyExclusiveCallbackGroup()
        self.client_group = MutuallyExclusiveCallbackGroup()

        # Subscriber in its own group
        self.subscription = self.create_subscription(
            Int32, 'numbers', self.pipeline_callback, 10,
            callback_group=self.sub_group
        )

        # Service client in DIFFERENT group
        self.client = self.create_client(
            AddTwoInts, 'doubler',
            callback_group=self.client_group
        )

    def pipeline_callback(self, msg):
        # 1. RECEIVE
        value = msg.data

        # 2. CALL SERVICE (BLOCKING!)
        request = AddTwoInts.Request()
        request.a = value
        response = self.client.call(request)  # Blocks until response

        # 3. CONTINUE with result
        doubled = response.sum

        # 4. PUBLISH
        self.publisher.publish(Int32(data=doubled))


def main():
    node = SyncPipeline()
    executor = MultiThreadedExecutor()  # Required for blocking calls
    executor.add_node(node)
    executor.spin()
```

### Running the Demo

**Launch all 3 nodes with combined logging:**

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch fast_streams_tutorial sync_demo.launch.py 2>&1 | tee execution_logs/sync_demo.log
```

**Example output (all nodes interleaved):**

```
[fast_publisher-3]  Published: 5
[sync_pipeline-2]   [1. RECEIVE] Got: 5
[sync_pipeline-2]   [2. CALL SERVICE] Sending 5 to doubler...
[doubler_service-1] Doubling: 5 → 10
[sync_pipeline-2]   [3. GOT RESPONSE] 5 → 10
[sync_pipeline-2]   [4. PUBLISH] Sent: 10
[sync_pipeline-2]   ---
```

**Notice:** The flow is completely synchronous. Each number goes through the full pipeline before the next one starts.

### Files

| File | Purpose |
|------|---------|
| `fast_publisher.py` | Publishes numbers at 10 Hz |
| `doubler_service.py` | Service that doubles numbers (single-threaded) |
| `sync_pipeline.py` | Synchronous pipeline with blocking service call |
| `launch/sync_demo.launch.py` | Launches all 3 nodes together |
| `launch/execution_logs/` | Directory for combined log files |

---

## Exercise 5: Sensor Fusion (Complete Example)

The final exercise chains **3 service calls** synchronously in one callback.

### Architecture

```
┌────────────────┐     sensor_data    ┌──────────────────┐     fused_output
│ sensor_publisher│ ────────────────► │  fusion_pipeline │ ──────────────────►
│   (2 Hz)       │                    │                  │
└────────────────┘                    └────────┬─────────┘
                                               │
                          ┌────────────────────┼────────────────────┐
                          ▼                    ▼                    ▼
                    ┌──────────┐         ┌──────────┐         ┌──────────┐
                    │ validate │         │ process  │         │  enrich  │
                    │ Kitchen A│         │ Kitchen B│         │ Kitchen C│
                    │ (valid?) │         │  (×2)    │         │  (+100)  │
                    └──────────┘         └──────────┘         └──────────┘
```

### Inside the Fusion Pipeline

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         FUSION_PIPELINE NODE                             │
│                                                                          │
│  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐            │
│  │ sub_group │  │ validate_ │  │ process_  │  │ enrich_   │            │
│  │           │  │ group     │  │ group     │  │ group     │            │
│  │ Waiter 1  │  │ Waiter 2  │  │ Waiter 3  │  │ Waiter 4  │            │
│  └───────────┘  └───────────┘  └───────────┘  └───────────┘            │
│                                                                          │
│  ┌────────────────────────────────────────────────────────────────┐    │
│  │                      fusion_callback()                          │    │
│  │                                                                 │    │
│  │   1. RECEIVE sensor reading                                     │    │
│  │          │                                                      │    │
│  │          ▼                                                      │    │
│  │   2. CALL validate_service (Kitchen A) ─── WAIT ───► response  │    │
│  │          │                                                      │    │
│  │          ▼ (if valid)                                          │    │
│  │   3. CALL process_service (Kitchen B) ─── WAIT ───► response   │    │
│  │          │                                                      │    │
│  │          ▼                                                      │    │
│  │   4. CALL enrich_service (Kitchen C) ─── WAIT ───► response    │    │
│  │          │                                                      │    │
│  │          ▼                                                      │    │
│  │   5. PUBLISH fused result                                       │    │
│  │                                                                 │    │
│  └────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
```

### The Code Pattern

```python
class FusionPipeline(Node):
    def __init__(self):
        super().__init__('fusion_pipeline')

        # 4 separate callback groups (4 waiters)
        self.sub_group = MutuallyExclusiveCallbackGroup()
        self.validate_group = MutuallyExclusiveCallbackGroup()
        self.process_group = MutuallyExclusiveCallbackGroup()
        self.enrich_group = MutuallyExclusiveCallbackGroup()

        # Subscriber in its own group
        self.subscription = self.create_subscription(
            Int32, 'sensor_data', self.fusion_callback, 10,
            callback_group=self.sub_group
        )

        # Each service client in its own group
        self.validate_client = self.create_client(
            AddTwoInts, 'validate', callback_group=self.validate_group)
        self.process_client = self.create_client(
            AddTwoInts, 'process', callback_group=self.process_group)
        self.enrich_client = self.create_client(
            AddTwoInts, 'enrich', callback_group=self.enrich_group)

    def fusion_callback(self, msg):
        # 1. RECEIVE
        value = msg.data

        # 2. VALIDATE (blocking)
        validated = self.validate_client.call(request)
        if validated.sum == -1:
            return  # Stop pipeline if invalid

        # 3. PROCESS (blocking)
        processed = self.process_client.call(request)

        # 4. ENRICH (blocking)
        enriched = self.enrich_client.call(request)

        # 5. PUBLISH
        self.publisher.publish(Int32(data=enriched.sum))
```

### Running the Demo

```bash
ros2 launch fast_streams_tutorial fusion_demo.launch.py
```

Or with logging:
```bash
ros2 launch fast_streams_tutorial fusion_demo.launch.py 2>&1 | tee execution_logs/fusion_demo.log
```

### Example Output

```
[sensor_publisher]  Published: 5
[fusion_pipeline]   ═══════════════════════════════════
[fusion_pipeline]   [1. RECEIVE] Sensor data: 5
[fusion_pipeline]   [2. VALIDATE] Calling Kitchen A...
[validate_service]  [VALIDATE] 5 ✓ valid
[fusion_pipeline]   [2. VALIDATE] Passed: 5
[fusion_pipeline]   [3. PROCESS] Calling Kitchen B...
[process_service]   [PROCESS] 5 × 2 = 10
[fusion_pipeline]   [3. PROCESS] Result: 10
[fusion_pipeline]   [4. ENRICH] Calling Kitchen C...
[enrich_service]    [ENRICH] 10 + 100 = 110
[fusion_pipeline]   [4. ENRICH] Result: 110
[fusion_pipeline]   [5. PUBLISH] Final output: 110
[fusion_pipeline]       Pipeline: 5 → validate → ×2 → +100 → 110
```

### Early Termination on Invalid Data

```
[sensor_publisher]  Published: -1 (invalid reading!)
[fusion_pipeline]   [1. RECEIVE] Sensor data: -1
[fusion_pipeline]   [2. VALIDATE] Calling Kitchen A...
[validate_service]  [VALIDATE] -1 ✗ invalid
[fusion_pipeline]   [2. VALIDATE] REJECTED - stopping pipeline
```

The pipeline stops immediately - no wasted calls to Kitchen B or C.

### Files

| File | Purpose |
|------|---------|
| `sensor_publisher.py` | Simulates sensor readings (2 Hz) |
| `validate_service.py` | Kitchen A: validates data |
| `process_service.py` | Kitchen B: transforms data (×2) |
| `enrich_service.py` | Kitchen C: enriches data (+100) |
| `fusion_pipeline.py` | Main pipeline with 4 callback groups |
| `launch/fusion_demo.launch.py` | Launches all 5 nodes together |
