# ROS2 Services Tutorial

## Creating a New Package

### Command
```bash
cd ~/ros2_ws/src
ros2 pkg create <package_name> --build-type ament_python --dependencies <dep1> <dep2> ...
```

### Example (what we ran)
```bash
cd ~/ros2_ws/src
ros2 pkg create service_tutorial --build-type ament_python --dependencies rclpy example_interfaces
```

### Arguments Explained

| Argument | Meaning |
|----------|---------|
| `service_tutorial` | Package name |
| `--build-type ament_python` | Python package (vs `ament_cmake` for C++) |
| `--dependencies rclpy` | ROS2 Python library |
| `--dependencies example_interfaces` | Contains `AddTwoInts` service type |

### What It Creates

```
src/service_tutorial/
├── package.xml              ← Package metadata & dependencies
├── setup.py                 ← Python build config & entry points
├── setup.cfg                ← Install paths
├── resource/
│   └── service_tutorial     ← Marker file for ROS2
├── service_tutorial/        ← Python module (your code here)
│   └── __init__.py
└── test/                    ← Test files
```

### After Creating

1. Add your `.py` files to `service_tutorial/service_tutorial/`
2. Register them in `setup.py` under `entry_points`
3. Build with `build-project` or `colcon build --symlink-install`
4. Source with `source install/setup.bash`

---

## Topics vs Services

| | Topics (pub/sub) | Services (req/res) |
|--|------------------|-------------------|
| Pattern | Broadcast, fire-and-forget | Call and wait for response |
| Use case | Sensor streams, continuous data | Commands, queries, actions |
| Async/Sync | Asynchronous | Synchronous (blocks until response) |
| Example | Camera frames, robot position | "Move arm to X", "Get battery level" |

### Visual Comparison

**Topic (one-way broadcast):**
```
Publisher ──── message ────► Subscriber
              message ────► Subscriber
              message ────► Subscriber
```

**Service (request/response):**
```
Client ──── request ────► Server
       ◄─── response ────
```

---

## The Shop Analogy

Think of services like a **shop**:

```
┌─────────────────────────────────────────────────────────────┐
│                    THE MATH SHOP                            │
│                  "add_two_ints"                             │
│                                                             │
│   ORDER FORM (Request):        RECEIPT (Response):          │
│   ┌─────────────────┐          ┌─────────────────┐          │
│   │ a: ___          │          │ sum: ___        │          │
│   │ b: ___          │          │                 │          │
│   └─────────────────┘          └─────────────────┘          │
│                                                             │
│   Customer fills the order,    Shop fills the receipt,      │
│   shop processes it.           customer takes it home.      │
└─────────────────────────────────────────────────────────────┘
```

| Real World | ROS2 Service |
|------------|--------------|
| Shop name | Service name (`'add_two_ints'`) |
| Shop type (bakery, math shop) | Service type (`AddTwoInts`) |
| Order form | `Request` object |
| Receipt | `Response` object |
| Shop owner | Server node |
| Customer | Client node |

### The Interaction

```
CUSTOMER (Client)                         SHOP (Server)
      │                                        │
      │  1. "Is the shop open?"                │
      │ ──────────────────────────────────────►│
      │        "Yes, I'm ready!"               │
      │◄────────────────────────────────────── │
      │                                        │
      │  2. Fills order form:                  │
      │     a = 5                              │
      │     b = 3                              │
      │                                        │
      │  3. Hands over order                   │
      │ ──────────────────────────────────────►│
      │                                        │ 4. Processes order:
      │                                        │    sum = 5 + 3 = 8
      │                                        │
      │        Receipt: sum = 8                │
      │◄────────────────────────────────────── │ 5. Returns receipt
      │                                        │
      │  6. Customer reads receipt             │
```

---

## Service Types (The Order Forms)

Topics use **message types** (`String`, `Int32`).
Services use **service types** with **two parts**:

```
# Request fields
---
# Response fields
```

### AddTwoInts Service Type
```
int64 a
int64 b
---
int64 sum
```

Import it with:
```python
from example_interfaces.srv import AddTwoInts
```

### Common Built-in Service Types

| Type | Package | Use |
|------|---------|-----|
| `AddTwoInts` | `example_interfaces.srv` | Tutorial/testing |
| `SetBool` | `std_srvs.srv` | Enable/disable something |
| `Trigger` | `std_srvs.srv` | Trigger an action (no input) |
| `Empty` | `std_srvs.srv` | No request or response data |

---

## Creating a Service Server

### Key Code

```python
from example_interfaces.srv import AddTwoInts

# In __init__
self.srv = self.create_service(
    AddTwoInts,           # Service type
    'add_two_ints',       # Service name
    self.callback         # Handler function
)

# Callback: receives request, must return response
def callback(self, request, response):
    response.sum = request.a + request.b
    return response  # Must return!
```

### Complete Server: add_server.py

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class AddServer(Node):
    def __init__(self):
        super().__init__('add_server')

        self.srv = self.create_service(
            AddTwoInts,
            'add_two_ints',
            self.add_callback
        )

        self.get_logger().info('Add Server ready.')

    def add_callback(self, request, response):
        response.sum = request.a + request.b
        self.get_logger().info(f'{request.a} + {request.b} = {response.sum}')
        return response


def main(args=None):
    rclpy.init(args=args)
    node = AddServer()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

---

## Creating a Service Client

### Key Code

```python
from example_interfaces.srv import AddTwoInts

# In __init__
self.client = self.create_client(AddTwoInts, 'add_two_ints')

# Wait for server to exist
while not self.client.wait_for_service(timeout_sec=1.0):
    self.get_logger().info('Waiting for server...')

# Send request
request = AddTwoInts.Request()
request.a = 5
request.b = 3
future = self.client.call_async(request)

# Wait for response
rclpy.spin_until_future_complete(self, future)
result = future.result()  # result.sum = 8
```

### Complete Client: add_client.py

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class AddClient(Node):
    def __init__(self):
        super().__init__('add_client')

        self.client = self.create_client(AddTwoInts, 'add_two_ints')

        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for server...')

        self.get_logger().info('Connected to server!')

    def send_request(self, a, b):
        request = AddTwoInts.Request()
        request.a = a
        request.b = b

        future = self.client.call_async(request)
        rclpy.spin_until_future_complete(self, future)

        return future.result()


def main(args=None):
    rclpy.init(args=args)
    node = AddClient()

    result = node.send_request(5, 3)
    node.get_logger().info(f'Result: 5 + 3 = {result.sum}')

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

---

## Registering Nodes in setup.py

Add both to `entry_points`:

```python
entry_points={
    'console_scripts': [
        'add_server = service_tutorial.add_server:main',
        'add_client = service_tutorial.add_client:main',
    ],
},
```

---

## Running the Service

### Terminal 1 - Start Server
```bash
source ~/ros2_ws/install/setup.bash
ros2 run service_tutorial add_server
```

Output:
```
[INFO] [add_server]: Add Server ready.
```

### Terminal 2 - Run Client
```bash
source ~/ros2_ws/install/setup.bash
ros2 run service_tutorial add_client
```

Output:
```
[INFO] [add_client]: Connected to server!
[INFO] [add_client]: Result: 5 + 3 = 8
```

Server shows:
```
[INFO] [add_server]: 5 + 3 = 8
```

---

## Useful Service Commands

```bash
# List all services
ros2 service list

# Get service type
ros2 service type /add_two_ints

# Call service from command line
ros2 service call /add_two_ints example_interfaces/srv/AddTwoInts "{a: 10, b: 20}"
```

---

## Server vs Client Summary

| | Server | Client |
|--|--------|--------|
| Creates | `create_service()` | `create_client()` |
| Role | Waits for requests, returns response | Sends requests, receives response |
| Callback | `callback(request, response)` → returns response | N/A (uses futures) |
| Lifecycle | Runs forever (`spin`) | Can exit after getting response |

---

## Step-by-Step Code Walkthrough

### Step 1: The Imports (both files)

```python
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts
```

| Import | What it is |
|--------|------------|
| `rclpy` | **R**OS **C**lient **L**ibrary for **Py**thon |
| `Node` | Base class for all nodes |
| `AddTwoInts` | The "order form template" - defines what request/response look like |

### Step 2: Understanding AddTwoInts

`AddTwoInts` is a **service type** - it defines the contract between client and server.

```python
from example_interfaces.srv import AddTwoInts

# The service type gives you two classes:
AddTwoInts.Request   # The order form (what client sends)
AddTwoInts.Response  # The receipt (what server returns)
```

Inside `AddTwoInts`:
```
Request:              Response:
├── a (int64)         └── sum (int64)
└── b (int64)
```

**Using it:**
```python
# Client creates and fills the request
request = AddTwoInts.Request()
request.a = 5
request.b = 3

# Server receives request, fills response
response.sum = request.a + request.b  # response.sum = 8
```

### Step 3: Server - Opening the Shop

```python
self.srv = self.create_service(
    AddTwoInts,        # What type of orders we accept
    'add_two_ints',    # Our shop name (clients search for this)
    self.add_callback  # Who processes the orders
)
```

This says: *"I'm opening a shop called 'add_two_ints' that accepts AddTwoInts orders, and `add_callback` will process them."*

### Step 4: Server - Processing Orders (The Callback)

```python
def add_callback(self, request, response):
    response.sum = request.a + request.b
    return response  # MUST return!
```

| Parameter | What it is | Shop analogy |
|-----------|------------|--------------|
| `request` | What client sent | The filled order form |
| `response` | What you fill in | The blank receipt |
| `return response` | Send it back | Hand receipt to customer |

**Important:** Unlike topic callbacks, you MUST `return response`.

### Step 5: Client - Finding the Shop

```python
self.client = self.create_client(AddTwoInts, 'add_two_ints')
```

*"I'm a customer looking for a shop called 'add_two_ints' that accepts AddTwoInts orders."*

### Step 6: Client - Waiting for Shop to Open

```python
while not self.client.wait_for_service(timeout_sec=1.0):
    self.get_logger().info('Waiting for server...')
```

The shop (server) might not be running yet:

```
Client: "Is 'add_two_ints' open?" → No  → wait 1 sec
Client: "Is 'add_two_ints' open?" → No  → wait 1 sec
Client: "Is 'add_two_ints' open?" → Yes! → continue
```

### Step 7: Client - Filling the Order Form

```python
request = AddTwoInts.Request()  # Get a blank order form
request.a = 5                    # Fill it in
request.b = 3
```

### Step 8: Client - Placing the Order

```python
future = self.client.call_async(request)       # Hand over the order
rclpy.spin_until_future_complete(self, future)  # Wait at the counter
result = future.result()                         # Get the receipt
```

| Line | What happens | Shop analogy |
|------|--------------|--------------|
| `call_async(request)` | Send order, get a ticket | "Order #42, please wait" |
| `spin_until_future_complete` | Wait for order | Standing at the counter |
| `future.result()` | Get the response | Receiving your receipt |

**Why `async` + `spin_until_future_complete`?**
- `call_async` doesn't block - it returns immediately with a "future" (a promise)
- `spin_until_future_complete` blocks until the future has a result
- This pattern allows ROS2 to handle other callbacks while waiting

### Step 9: Reading the Receipt

```python
result = future.result()
print(result.sum)  # 8
```

`result` is an `AddTwoInts.Response` object with `sum` filled in by the server.

---

## Complete Flow Diagram

```
add_client.py                              add_server.py
─────────────                              ─────────────
     │                                           │
     │ create_client(AddTwoInts, 'add_two_ints') │ create_service(AddTwoInts, 'add_two_ints', callback)
     │                                           │
     │           wait_for_service()              │
     │ ─────────────────────────────────────────►│ (server is spinning, ready)
     │                                           │
     │ request = AddTwoInts.Request()            │
     │ request.a = 5                             │
     │ request.b = 3                             │
     │                                           │
     │         call_async(request)               │
     │ ─────────────────────────────────────────►│ add_callback(request, response)
     │                                           │   response.sum = 5 + 3
     │   spin_until_future_complete()            │   return response
     │              (waiting...)                 │
     │                                           │
     │◄───────────────────────────────────────── │ response sent back
     │                                           │
     │ result = future.result()                  │
     │ result.sum == 8                           │
     │                                           │
     ▼                                           ▼
  (exits)                              (keeps spinning for more requests)
```
