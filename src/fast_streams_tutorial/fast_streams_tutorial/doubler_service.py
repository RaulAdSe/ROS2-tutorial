#!/usr/bin/env python3
"""
Exercise 4: Doubler Service

A simple service that doubles a number.
This simulates "calling another node for processing."
"""
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts  # Reusing existing srv type


class DoublerService(Node):
    def __init__(self):
        super().__init__('doubler_service')

        # Service: we'll use AddTwoInts but ignore 'b', just double 'a'
        self.srv = self.create_service(
            AddTwoInts,
            'doubler',
            self.double_callback
        )

        self.get_logger().info('Doubler Service ready')

    def double_callback(self, request, response):
        # Double the input (ignore request.b)
        response.sum = request.a * 2
        self.get_logger().info(f'Doubling: {request.a} → {response.sum}')
        return response


def main(args=None):
    rclpy.init(args=args)
    node = DoublerService()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
