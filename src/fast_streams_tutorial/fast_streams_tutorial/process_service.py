#!/usr/bin/env python3
"""
Exercise 5: Process Service (Kitchen B)

Transforms the sensor data.
Returns: value * 2 (doubles it)
"""
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class ProcessService(Node):
    def __init__(self):
        super().__init__('process_service')

        self.srv = self.create_service(
            AddTwoInts,
            'process',
            self.process_callback
        )

        self.get_logger().info('Process Service (Kitchen B) ready')

    def process_callback(self, request, response):
        value = request.a

        # Process: double the value
        response.sum = value * 2
        self.get_logger().info(f'[PROCESS] {value} × 2 = {response.sum}')

        return response


def main(args=None):
    rclpy.init(args=args)
    node = ProcessService()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
