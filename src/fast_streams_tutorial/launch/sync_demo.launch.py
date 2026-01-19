from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # Service node
        Node(
            package='fast_streams_tutorial',
            executable='doubler_service',
            name='doubler_service',
            output='screen'
        ),
        # Pipeline node
        Node(
            package='fast_streams_tutorial',
            executable='sync_pipeline',
            name='sync_pipeline',
            output='screen'
        ),
        # Publisher node
        Node(
            package='fast_streams_tutorial',
            executable='fast_publisher',
            name='fast_publisher',
            output='screen'
        ),
    ])
