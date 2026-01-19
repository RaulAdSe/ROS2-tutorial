# ROS2 First Node Tutorial

## Workspace Setup

### Structure
```
ros2_ws/
├── build/        # Build artifacts (generated)
├── install/      # Installed packages (generated)
├── log/          # Build logs (generated)
├── src/          # Your source packages
│   └── my_first_ws/
│       ├── my_first_ws/      # Python module (your code goes here)
│       │   ├── __init__.py
│       │   └── hello_publisher.py
│       ├── package.xml
│       ├── setup.py
│       ├── setup.cfg
│       ├── resource/
│       └── test/
├── .venv/        # Python virtual environment
└── .envrc        # Direnv auto-activation
```

### Why Two Folders With the Same Name?

```
src/my_first_ws/          ← ROS2 package (metadata: package.xml, setup.py)
    └── my_first_ws/      ← Python module (actual code: .py files)
```

This is **standard Python packaging**, not a bug:
- **Outer folder** = ROS2 package definition (build config, dependencies)
- **Inner folder** = Python importable module (needs `__init__.py`)

When you write `from my_first_ws.hello_publisher import main`, Python looks for a folder named `my_first_ws/` containing `__init__.py`.

This pattern is used by most Python packages (`numpy/numpy/`, `requests/requests/`, etc.).

### Commands
```bash
# Initialize workspace (creates .venv and .envrc)
initialize-project

# Build all packages
build-project

# Source workspace (required before running nodes)
source install/setup.bash
```

---

## Sourcing Explained

### The 3 Things That Need Sourcing

| What | Command | Purpose |
|------|---------|---------|
| ROS2 Core | `source /opt/ros/jazzy/setup.bash` | Base ROS2 tools (`ros2` command, core libraries) |
| Your Workspace | `source ~/ros2_ws/install/setup.bash` | Your custom packages (e.g., `my_first_ws`) |
| Python Venv | `source .venv/bin/activate` | Python dependencies for your project |

### How It's Automated

**~/.bashrc** (runs on every new terminal):
```bash
source /opt/ros/jazzy/setup.bash
source /home/gen-dev-03/ros2_ws/install/setup.bash
eval "$(direnv hook bash)"
```

**~/ros2_ws/.envrc** (auto-runs via direnv when you `cd` into the folder):
```bash
source .venv/bin/activate
```

### What Happens in Practice

1. **Open new terminal** → ROS2 core + workspace already sourced (from bashrc)
2. **`cd ~/ros2_ws`** → direnv detects `.envrc` and auto-activates the venv
3. **You see `(.venv)` in prompt** → Everything is ready

### When to Manually Source

After rebuilding packages, you may need to re-source the workspace:
```bash
source install/setup.bash
```

Or simply open a new terminal (bashrc will source it automatically).

### Direnv Flow
```
cd ~/ros2_ws
     │
     ▼
direnv detects .envrc
     │
     ▼
Runs: source .venv/bin/activate
     │
     ▼
venv is active (prompt may not show it)
     │
     ▼
cd out of folder → venv deactivates automatically
```

**Note:** Direnv blocks prompt changes for security, so `(.venv)` may not appear. Verify with:
```bash
which python3
# Should show: ~/ros2_ws/.venv/bin/python3
```

---

## Imports Explained

| Import | What it is |
|--------|------------|
| `rclpy` | **R**OS **C**lient **L**ibrary for **Py**thon - main ROS2 Python library |
| `rclpy.node.Node` | Base class all nodes inherit from |
| `std_msgs.msg.String` | Standard message type for text strings |

Other common message types you'll encounter:
- `std_msgs.msg.Int32` - integers
- `std_msgs.msg.Float64` - floats
- `geometry_msgs.msg.Twist` - velocity (linear + angular)
- `sensor_msgs.msg.Image` - camera images

---

## Core Concepts

### Concept 1: Every Node is a Class
```python
from rclpy.node import Node

class HelloPublisher(Node):
    def __init__(self):
        super().__init__('hello_publisher')  # Node name
```
- The string `'hello_publisher'` is how your node appears in ROS2
- The `Node` base class provides: logging, timers, publishers, subscribers

### Concept 2: Main Entry Point
```python
import rclpy

def main(args=None):
    rclpy.init(args=args)      # Start ROS2 communications
    node = HelloPublisher()     # Create your node
    rclpy.spin(node)            # Event loop (like asyncio.run())
    rclpy.shutdown()            # Cleanup
```
- `rclpy.spin(node)` keeps the node alive and processes callbacks

### Concept 3: Creating a Publisher
```python
from std_msgs.msg import String

self.publisher = self.create_publisher(String, 'hello_topic', 10)
```
| Argument | Meaning |
|----------|---------|
| `String` | Message type |
| `'hello_topic'` | Topic name (others subscribe to this) |
| `10` | Queue size (message buffer) |

### Concept 4: Timers and Callbacks
```python
# In __init__
self.timer = self.create_timer(1.0, self.timer_callback)

# Callback method
def timer_callback(self):
    msg = String()
    msg.data = 'Hello World!'
    self.publisher.publish(msg)
    self.get_logger().info(f'Published: {msg.data}')
```

Flow:
```
spin() event loop
    │
    ├── 1 sec ──► timer_callback() ──► publish()
    ├── 1 sec ──► timer_callback() ──► publish()
    └── ... forever until Ctrl+C
```

### Concept 5: Registering Your Node
Edit `setup.py` entry_points:
```python
entry_points={
    'console_scripts': [
        'hello_publisher = my_first_ws.hello_publisher:main',
    ],
},
```

Format explained:
```
'hello_publisher = my_first_ws.hello_publisher:main'
      │                  │              │        │
      │                  │              │        └── function to call
      │                  │              └── file name (.py)
      │                  └── package folder
      └── command name (ros2 run <pkg> <this>)
```

---

## Complete Example: hello_publisher.py

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class HelloPublisher(Node):
    """A simple publisher node that sends 'Hello World' every second."""

    def __init__(self):
        # Initialize parent Node class with node name
        super().__init__('hello_publisher')

        # Create publisher: (message_type, topic_name, queue_size)
        self.publisher = self.create_publisher(String, 'hello_topic', 10)

        # Create timer: (interval_seconds, callback_function)
        self.timer = self.create_timer(1.0, self.timer_callback)

        self.get_logger().info('Node started!')

    def timer_callback(self):
        """Called every 1 second by the timer."""
        msg = String()               # Create empty message object
        msg.data = 'Hello World!'    # Set the text content
        self.publisher.publish(msg)  # Publish to 'hello_topic'
        self.get_logger().info(f'Published: {msg.data}')


def main(args=None):
    rclpy.init(args=args)      # Initialize ROS2 communications
    node = HelloPublisher()    # Create our node instance
    rclpy.spin(node)           # Event loop - keeps node alive
    rclpy.shutdown()           # Cleanup when Ctrl+C


if __name__ == '__main__':
    main()
```

---

## Running Your Node

```bash
# 1. Build the package
build-project

# 2. Source the workspace
source install/setup.bash

# 3. Run the node
ros2 run my_first_ws hello_publisher
```

---

## Useful ROS2 Commands

```bash
# List running nodes
ros2 node list

# List all topics
ros2 topic list

# Listen to a topic
ros2 topic echo /hello_topic

# Get info about a topic
ros2 topic info /hello_topic
```

---

## Logging

### Log Format
```
[INFO] [1737283200.123456789] [hello_publisher]: Node started!
  │           │                      │               │
  │           │                      │               └── Your message
  │           │                      └── Node name
  │           └── Timestamp (Unix epoch + nanoseconds)
  └── Log level (DEBUG, INFO, WARN, ERROR, FATAL)
```

### Log Locations
| Location | Purpose |
|----------|---------|
| `~/.ros/log/` | Runtime logs (node output) |
| `~/ros2_ws/log/` | Build logs (colcon output) |

### Log Commands
```bash
# View latest runtime log
cat ~/.ros/log/*.log | tail -20

# Watch logs in real-time
tail -f ~/.ros/log/*.log
```

---

## Publisher/Subscriber Pattern

```
┌─────────────┐         topic: /hello          ┌─────────────┐
│  Your Node  │  ───── "Hello World #1" ─────► │  Listeners  │
│ (publisher) │  ───── "Hello World #2" ─────► │ (any node)  │
└─────────────┘                                └─────────────┘
```

- **Publisher**: Broadcasts messages to a topic
- **Subscriber**: Listens to messages on a topic
- **Topic**: Named channel for messages (e.g., `/hello_topic`)
- Multiple publishers and subscribers can use the same topic

---

## Reading from Topics (Without Writing a Subscriber)

You don't need to write a subscriber node to see what's being published. Use these instead:

### Option 1: Command Line
```bash
# Listen to a topic in real-time
ros2 topic echo /hello_topic
```

### Option 2: Logs
```bash
# Runtime logs are stored here
cat ~/.ros/log/*.log
```

### Option 3: ROS2 Commands
```bash
ros2 topic list              # See all topics
ros2 topic info /hello_topic # See publisher/subscriber count
ros2 topic hz /hello_topic   # See publish rate
```

---

## Optional: Writing a Subscriber Node

Only needed when you want to **process** incoming messages in code (not just view them).

```python
from std_msgs.msg import String

# In __init__
self.subscription = self.create_subscription(
    String,              # Message type
    'hello_topic',       # Topic to listen to
    self.callback,       # Called on each message
    10                   # Queue size
)

# Callback receives the message
def callback(self, msg):
    self.get_logger().info(f'Received: {msg.data}')
```

| | Publisher | Subscriber |
|--|-----------|------------|
| Creates | `create_publisher()` | `create_subscription()` |
| Action | `publish(msg)` | callback receives `msg` |
| Direction | Sends out | Receives in |

---

## Resources

- [Robotics Backend ROS2 Tutorials](https://roboticsbackend.com/category/ros2/)
- [How to Learn ROS2](https://roboticsbackend.com/how-to-learn-ros2/)
- [ROS2 Python Publisher Example](https://roboticsbackend.com/ros2-python-publisher-example/)
