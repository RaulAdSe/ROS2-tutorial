#!/usr/bin/env python3
"""
Exercise 5: Sensor Publisher

Simulates a sensor publishing readings.
Publishes numbers: 0, 1, 2, ... and occasionally a -1 (invalid reading)
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32


class SensorPublisher(Node):
    def __init__(self):
        super().__init__('sensor_publisher')

        self.publisher = self.create_publisher(Int32, 'sensor_data', 10)

        # Publish every 500ms (2 Hz) - slower so we can see the pipeline
        self.timer = self.create_timer(0.5, self.timer_callback)

        self.count = 0
        self.get_logger().info('Sensor Publisher started (2 Hz)')

    def timer_callback(self):
        msg = Int32()

        # Every 5th reading is invalid (-1) to test validation
        if self.count % 5 == 4:
            msg.data = -1
            self.get_logger().warn(f'Published: {msg.data} (invalid reading!)')
        else:
            msg.data = self.count
            self.get_logger().info(f'Published: {msg.data}')

        self.publisher.publish(msg)
        self.count += 1


def main(args=None):
    rclpy.init(args=args)
    node = SensorPublisher()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == '__main__':
    main()
