"""
Exercise 3: Single-Callback Pipeline Demo

Runs:
- fast_publisher: publishes numbers at 10 Hz
- pipeline_node: receives, validates, transforms, filters, publishes
"""
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # Publisher
        Node(
            package='fast_streams_tutorial',
            executable='fast_publisher',
            name='fast_publisher',
            output='screen'
        ),
        # Pipeline (single callback with multiple stages)
        Node(
            package='fast_streams_tutorial',
            executable='pipeline_node',
            name='pipeline_node',
            output='screen'
        ),
    ])
