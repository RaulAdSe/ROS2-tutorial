from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # Kitchen A: Validate Service
        Node(
            package='fast_streams_tutorial',
            executable='validate_service',
            name='validate_service',
            output='screen'
        ),
        # Kitchen B: Process Service
        Node(
            package='fast_streams_tutorial',
            executable='process_service',
            name='process_service',
            output='screen'
        ),
        # Kitchen C: Enrich Service
        Node(
            package='fast_streams_tutorial',
            executable='enrich_service',
            name='enrich_service',
            output='screen'
        ),
        # The Fusion Pipeline (waiter visiting all kitchens)
        Node(
            package='fast_streams_tutorial',
            executable='fusion_pipeline',
            name='fusion_pipeline',
            output='screen'
        ),
        # Sensor (customer placing orders)
        Node(
            package='fast_streams_tutorial',
            executable='sensor_publisher',
            name='sensor_publisher',
            output='screen'
        ),
    ])
