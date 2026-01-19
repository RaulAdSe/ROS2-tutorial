#!/usr/bin/env python3
"""
Exercise 1: Fast Publisher

Publishes incrementing numbers at 10 Hz (every 100ms).
This simulates a sensor producing data faster than we can process.
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32


class FastPublisher(Node):
    def __init__(self):
        super().__init__('fast_publisher')

        # Publisher: sends Int32 messages to 'numbers' topic
        self.publisher = self.create_publisher(Int32, 'numbers', 10)

        # Timer: fires every 100ms (10 Hz)
        self.timer = self.create_timer(0.1, self.timer_callback)

        self.count = 0
        self.get_logger().info('Fast Publisher started (10 Hz)')

    def timer_callback(self):
        msg = Int32()
        msg.data = self.count
        self.publisher.publish(msg)

        self.get_logger().info(f'Published: {self.count}')
        self.count += 1


def main(args=None):
    rclpy.init(args=args)
    node = FastPublisher()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
