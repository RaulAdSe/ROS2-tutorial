#!/usr/bin/env python3
"""
Exercise 4: Synchronous Pipeline with Service Call (FIXED)

The KEY pattern: calling a service and BLOCKING until response,
all inside a single callback.

THE FIX:
- Use MultiThreadedExecutor
- Put subscription and service client in DIFFERENT callback groups
- Use call() which blocks properly without deadlock
"""
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from std_msgs.msg import Int32
from example_interfaces.srv import AddTwoInts


class SyncPipeline(Node):
    def __init__(self):
        super().__init__('sync_pipeline')

        # CRITICAL: Two separate callback groups
        # This allows the service response to be processed
        # while the subscription callback is waiting
        self.sub_group = MutuallyExclusiveCallbackGroup()
        self.client_group = MutuallyExclusiveCallbackGroup()

        # Subscriber: in its own callback group
        self.subscription = self.create_subscription(
            Int32,
            'numbers',
            self.pipeline_callback,
            10,
            callback_group=self.sub_group
        )

        # Service client: in a DIFFERENT callback group
        self.client = self.create_client(
            AddTwoInts,
            'doubler',
            callback_group=self.client_group
        )

        # Publisher: sends final result
        self.publisher = self.create_publisher(Int32, 'processed', 10)

        # Wait for service to be available
        self.get_logger().info('Waiting for doubler service...')
        self.client.wait_for_service()
        self.get_logger().info('Sync Pipeline ready!')

    # =========================================================
    # THE SYNCHRONOUS PIPELINE - All in one callback
    # =========================================================
    def pipeline_callback(self, msg):
        """
        Receive → Call Service (BLOCK) → Publish

        All synchronous. All readable. One callback.
        """
        value = msg.data
        self.get_logger().info(f'[1. RECEIVE] Got: {value}')

        # -------------------------------------------------
        # SYNCHRONOUS SERVICE CALL
        # -------------------------------------------------
        request = AddTwoInts.Request()
        request.a = value
        request.b = 0  # unused

        self.get_logger().info(f'[2. CALL SERVICE] Sending {value} to doubler...')

        # BLOCKING CALL - this works because:
        # 1. MultiThreadedExecutor runs callbacks on separate threads
        # 2. Service client is in a different callback group
        # 3. So the response can arrive while this callback waits
        response = self.client.call(request)

        doubled = response.sum
        self.get_logger().info(f'[3. GOT RESPONSE] {value} → {doubled}')

        # -------------------------------------------------
        # Continue pipeline with the result
        # -------------------------------------------------
        result = Int32()
        result.data = doubled
        self.publisher.publish(result)
        self.get_logger().info(f'[4. PUBLISH] Sent: {doubled}')
        self.get_logger().info('---')


def main(args=None):
    rclpy.init(args=args)
    node = SyncPipeline()

    # CRITICAL: MultiThreadedExecutor needed for blocking calls
    executor = MultiThreadedExecutor()
    executor.add_node(node)

    try:
        executor.spin()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
