#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from example_interfaces.action import Fibonacci


class FibonacciClient(Node):
    def __init__(self):
        super().__init__('fibonacci_client')

        # Create action client: (node, type, name)
        self._action_client = ActionClient(self, Fibonacci, 'fibonacci')

        self.get_logger().info('Fibonacci Action Client ready.')

    def send_goal(self, order):
        """Send a goal to the server."""
        # Create goal message
        goal_msg = Fibonacci.Goal()
        goal_msg.order = order

        # Wait for server to be available
        self.get_logger().info('Waiting for server...')
        self._action_client.wait_for_server()

        # Send goal asynchronously with feedback callback
        self.get_logger().info(f'Sending goal: order={order}')
        self._send_goal_future = self._action_client.send_goal_async(
            goal_msg,
            feedback_callback=self.feedback_callback
        )

        # Add callback for when goal is accepted/rejected
        self._send_goal_future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        """Called when server accepts or rejects the goal."""
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().info('Goal rejected!')
            return

        self.get_logger().info('Goal accepted!')

        # Now wait for the result
        self._get_result_future = goal_handle.get_result_async()
        self._get_result_future.add_done_callback(self.get_result_callback)

    def feedback_callback(self, feedback_msg):
        """Called each time feedback is received."""
        sequence = feedback_msg.feedback.sequence
        self.get_logger().info(f'Feedback: {sequence}')

    def get_result_callback(self, future):
        """Called when result is received."""
        result = future.result().result
        self.get_logger().info(f'Result: {result.sequence}')

        # Shutdown after getting result
        rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = FibonacciClient()

    # Send goal: calculate 5 Fibonacci numbers
    node.send_goal(5)

    # Spin to process callbacks
    rclpy.spin(node)


if __name__ == '__main__':
    main()
