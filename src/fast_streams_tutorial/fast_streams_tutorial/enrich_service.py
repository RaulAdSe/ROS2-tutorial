#!/usr/bin/env python3
"""
Exercise 5: Enrich Service (Kitchen C)

Adds extra information to the processed data.
Returns: value + 100 (adds offset)
"""
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class EnrichService(Node):
    def __init__(self):
        super().__init__('enrich_service')

        self.srv = self.create_service(
            AddTwoInts,
            'enrich',
            self.enrich_callback
        )

        self.get_logger().info('Enrich Service (Kitchen C) ready')

    def enrich_callback(self, request, response):
        value = request.a

        # Enrich: add 100 offset
        response.sum = value + 100
        self.get_logger().info(f'[ENRICH] {value} + 100 = {response.sum}')

        return response


def main(args=None):
    rclpy.init(args=args)
    node = EnrichService()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
