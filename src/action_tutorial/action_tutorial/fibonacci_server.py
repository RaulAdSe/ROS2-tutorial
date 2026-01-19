#!/usr/bin/env python3
import time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer
from example_interfaces.action import Fibonacci


class FibonacciServer(Node):
    def __init__(self):
        super().__init__('fibonacci_server')

        # Create action server: (node, type, name, callback)
        self._action_server = ActionServer(
            self,
            Fibonacci,
            'fibonacci',
            self.execute_callback
        )

        self.get_logger().info('Fibonacci Action Server ready.')

    def execute_callback(self, goal_handle):
        """Called when a goal is received. This is where the work happens."""
        self.get_logger().info(f'Received goal: calculate {goal_handle.request.order} numbers')

        # Initialize feedback with starting sequence
        feedback_msg = Fibonacci.Feedback()
        feedback_msg.sequence = [0, 1]

        # Calculate Fibonacci sequence step by step
        for i in range(1, goal_handle.request.order):

            # Check if client requested cancellation
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                self.get_logger().info('Goal canceled')
                return Fibonacci.Result()

            # Calculate next number
            next_num = feedback_msg.sequence[-1] + feedback_msg.sequence[-2]
            feedback_msg.sequence.append(next_num)

            # Send feedback to client
            self.get_logger().info(f'Feedback: {feedback_msg.sequence}')
            goal_handle.publish_feedback(feedback_msg)

            # Simulate slow work (1 second per number)
            time.sleep(1.0)

        # Done! Mark as succeeded and return result
        goal_handle.succeed()

        result = Fibonacci.Result()
        result.sequence = feedback_msg.sequence

        self.get_logger().info(f'Goal completed: {result.sequence}')
        return result


def main(args=None):
    rclpy.init(args=args)
    node = FibonacciServer()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
