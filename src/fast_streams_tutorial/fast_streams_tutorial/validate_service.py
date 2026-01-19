#!/usr/bin/env python3
"""
Exercise 5: Validate Service (Kitchen A)

Checks if a sensor reading is valid.
Returns: 1 if valid, 0 if invalid (negative numbers are invalid)
"""
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class ValidateService(Node):
    def __init__(self):
        super().__init__('validate_service')

        self.srv = self.create_service(
            AddTwoInts,
            'validate',
            self.validate_callback
        )

        self.get_logger().info('Validate Service (Kitchen A) ready')

    def validate_callback(self, request, response):
        value = request.a

        # Validation: reject negative numbers
        if value >= 0:
            response.sum = value  # Pass through if valid
            self.get_logger().info(f'[VALIDATE] {value} ✓ valid')
        else:
            response.sum = -1  # Signal invalid
            self.get_logger().warn(f'[VALIDATE] {value} ✗ invalid')

        return response


def main(args=None):
    rclpy.init(args=args)
    node = ValidateService()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
