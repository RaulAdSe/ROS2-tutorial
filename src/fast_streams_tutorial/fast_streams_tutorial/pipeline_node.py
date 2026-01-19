#!/usr/bin/env python3
"""
Exercise 3: Single-Callback Pipeline

ALL processing happens in ONE callback, synchronously:
    receive → validate → transform → filter → publish

No callback hell. No scattered logic. Read top-to-bottom.
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32


class PipelineNode(Node):
    def __init__(self):
        super().__init__('pipeline_node')

        # Input: subscribe to raw numbers
        self.subscription = self.create_subscription(
            Int32,
            'numbers',
            self.pipeline_callback,  # ONE callback for everything
            10
        )

        # Output: publish processed results
        self.publisher = self.create_publisher(Int32, 'processed', 10)

        self.get_logger().info('Pipeline Node ready')

    # =========================================================
    # THE SINGLE CALLBACK - All logic lives here
    # =========================================================
    def pipeline_callback(self, msg):
        """
        This is the ENTIRE pipeline. Read top-to-bottom.
        No jumping between callbacks. No async confusion.
        """
        raw_value = msg.data
        self.get_logger().info(f'[RECEIVE] Got: {raw_value}')

        # Stage 1: Validate
        if not self.validate(raw_value):
            self.get_logger().warn(f'[VALIDATE] Rejected: {raw_value}')
            return  # Stop pipeline early

        # Stage 2: Transform
        transformed = self.transform(raw_value)
        self.get_logger().info(f'[TRANSFORM] {raw_value} → {transformed}')

        # Stage 3: Filter
        if not self.should_publish(transformed):
            self.get_logger().info(f'[FILTER] Skipping: {transformed}')
            return  # Stop pipeline early

        # Stage 4: Publish
        result = Int32()
        result.data = transformed
        self.publisher.publish(result)
        self.get_logger().info(f'[PUBLISH] Sent: {transformed}')

    # =========================================================
    # PIPELINE STAGES - Simple functions, easy to test
    # =========================================================
    def validate(self, value):
        """Stage 1: Only accept non-negative numbers."""
        return value >= 0

    def transform(self, value):
        """Stage 2: Double the value."""
        return value * 2

    def should_publish(self, value):
        """Stage 3: Only publish values divisible by 4."""
        return value % 4 == 0


def main(args=None):
    rclpy.init(args=args)
    node = PipelineNode()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
