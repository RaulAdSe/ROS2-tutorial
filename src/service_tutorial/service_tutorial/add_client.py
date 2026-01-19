#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class AddClient(Node):
    def __init__(self):
        super().__init__('add_client')

        # Create client for the service
        self.client = self.create_client(AddTwoInts, 'add_two_ints')

        # Wait for server to be available
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for server...')

        self.get_logger().info('Connected to server!')

    def send_request(self, a, b):
        request = AddTwoInts.Request()
        request.a = a
        request.b = b

        # Call async and wait for result
        future = self.client.call_async(request)
        rclpy.spin_until_future_complete(self, future)

        return future.result()


def main(args=None):
    rclpy.init(args=args)
    node = AddClient()

    # Send a request
    result = node.send_request(5, 3)
    node.get_logger().info(f'Result: 5 + 3 = {result.sum}')

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
