# Fast Streams Tutorial

A ROS2 tutorial focused on **synchronous pipelines** - processing data through multiple stages in ONE callback, minimizing callback hell.

## Philosophy

```
ASYNC (typical ROS2 - callback hell):
    callback_1 → callback_2 → callback_3 → callback_4
    (scattered logic, hard to debug)

SYNC (our approach):
    ┌─────────────────────────────────────────────────┐
    │  receive → process → service_call → publish     │
    │         ALL IN ONE CALLBACK                     │
    └─────────────────────────────────────────────────┘
```

## Exercises

### Exercise 3: Single-Callback Pipeline

Basic pipeline with multiple processing stages in one callback.

**Files:**
- `fast_publisher.py` - Publishes numbers at 10 Hz
- `pipeline_node.py` - Receives, validates, transforms, filters, publishes

**Run:**
```bash
ros2 launch fast_streams_tutorial exercise3_demo.launch.py
```

**What you'll learn:** All logic in one callback, readable top-to-bottom.

---

### Exercise 4: Synchronous Service Call

Call a service and **BLOCK** until response, inside a single callback.

**Files:**
- `fast_publisher.py` - Publishes numbers at 10 Hz
- `doubler_service.py` - Service that doubles numbers (Kitchen)
- `sync_pipeline.py` - Calls service synchronously using callback groups

**Run:**
```bash
ros2 launch fast_streams_tutorial sync_demo.launch.py
```

**What you'll learn:**
- `MultiThreadedExecutor` for blocking calls
- Separate `callback_groups` to avoid deadlock
- The "waiter and kitchen" pattern

---

### Exercise 5: Sensor Fusion (Complete Example)

Chain **3 service calls** synchronously in one callback.

**Files:**
- `sensor_publisher.py` - Simulates sensor readings
- `validate_service.py` - Kitchen A: validates data
- `process_service.py` - Kitchen B: transforms data (×2)
- `enrich_service.py` - Kitchen C: enriches data (+100)
- `fusion_pipeline.py` - Calls all 3 services in sequence

**Run:**
```bash
ros2 launch fast_streams_tutorial fusion_demo.launch.py
```

**What you'll learn:**
- Multiple service clients, each in its own callback group
- Complete synchronous pipeline: receive → validate → process → enrich → publish
- Early termination on invalid data

---

## Architecture

### Exercise 4: Sync Pipeline
```
┌─────────────────┐    'numbers'     ┌─────────────────┐    'processed'
│  fast_publisher │ ───────────────► │  sync_pipeline  │ ───────────────►
└─────────────────┘                  └────────┬────────┘
                                              │ service call
                                              ▼
                                     ┌─────────────────┐
                                     │ doubler_service │
                                     └─────────────────┘
```

### Exercise 5: Fusion Pipeline
```
┌────────────────┐     sensor_data    ┌──────────────────┐     fused_output
│ sensor_publisher│ ────────────────► │  fusion_pipeline │ ──────────────────►
└────────────────┘                    └────────┬─────────┘
                                               │
                          ┌────────────────────┼────────────────────┐
                          ▼                    ▼                    ▼
                    ┌──────────┐         ┌──────────┐         ┌──────────┐
                    │ validate │         │ process  │         │  enrich  │
                    └──────────┘         └──────────┘         └──────────┘
```

---

## The Restaurant Analogy

Understanding callback groups:

```
SINGLE-THREADED (default) = One waiter
    Waiter takes order → goes to kitchen → WAITS
    Problem: Who takes new orders? DEADLOCK.

MULTI-THREADED + SEPARATE CALLBACK GROUPS = Waiters with different jobs
    Waiter 1 (sub_group):    Takes orders
    Waiter 2 (client_group): Talks to kitchen

    Waiter 1 waits for kitchen...
    Waiter 2 brings response back!
    → No deadlock. Different jobs.
```

---

## Logging

Run any demo with combined logging:
```bash
ros2 launch fast_streams_tutorial fusion_demo.launch.py 2>&1 | tee execution_logs/my_log.log
```

Logs are saved in `launch/execution_logs/`.

---

## Build

```bash
cd ~/ros2_ws
colcon build --packages-select fast_streams_tutorial
source install/setup.bash
```
