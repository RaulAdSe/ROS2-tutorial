#!/usr/bin/env python3

# ROS2 Python client library
import rclpy
from rclpy.node import Node          # Base class for all nodes
from std_msgs.msg import String      # Message type for text


class HelloPublisher(Node):
    """A simple publisher node that sends 'Hello World' every second."""

    def __init__(self):
        # Initialize parent Node class with node name
        super().__init__('hello_publisher')

        # Create publisher: (message_type, topic_name, queue_size)
        self.publisher = self.create_publisher(String, 'hello_topic', 10)

        # Create timer: (interval_seconds, callback_function)
        self.timer = self.create_timer(1.0, self.timer_callback)

        self.get_logger().info('Node started!')

    def timer_callback(self):
        """Called every 1 second by the timer."""
        msg = String()               # Create empty message object
        msg.data = 'Hello World!'    # Set the text content
        self.publisher.publish(msg)  # Publish to 'hello_topic'
        self.get_logger().info(f'Published: {msg.data}')


def main(args=None):
    rclpy.init(args=args)      # Initialize ROS2 communications
    node = HelloPublisher()    # Create our node instance
    rclpy.spin(node)           # Event loop - keeps node alive
    rclpy.shutdown()           # Cleanup when Ctrl+C


if __name__ == '__main__':
    main()
